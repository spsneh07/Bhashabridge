import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import identity from './identity.js';

const nginx = readFileSync(new URL('nginx.conf', import.meta.url), 'utf8');
const routes = [...nginx.matchAll(/^ +~(\S+) (page|asset|data);/gm)]
    .map(([,pattern]) => new RegExp(pattern));
assert.equal(routes.length, 4);
for (const path of ['/offline-demo', '/api/offline-demo?topic=ohms_law&lang=hi',
    '/icon.svg', '/_next/static/chunks/app/offline-demo/page-abc.js'])
    assert(routes.some(re => re.test(path)));
for (const path of ['/ready','/health','/x/../offline-demo','//offline-demo',
    '/offline-demo%2f','/offline-demo.js','/_next/static/../x.js','/api/offline-demo?x=1'])
    assert(!routes.some(re => re.test(path)));

const framing = (...rawHeadersIn) => identity.framing({rawHeadersIn});
assert.equal(framing(), 'ok');
assert.equal(framing(['Content-Length','0']), 'ok');
assert.equal(framing(['Content-Length','1']), 'body');
assert.equal(framing(['Transfer-Encoding','chunked']), 'body');
assert.equal(framing(['X-Method-Override','POST']), 'override');
assert.equal(framing(['Cookie','x'.repeat(8192)]), 'large');
const email = ['Cf-Access-Authenticated-User-Email','forged'];
const subject = (...rawHeadersIn) => identity.subject({rawHeadersIn});
const payload = Buffer.from(JSON.stringify({sub:'reviewer',exp:Date.now()})).toString('base64url');
const jwt = ['Cf-Access-Jwt-Assertion', 'test.'+payload+'.fixture'];
assert.equal(subject(email), '');
assert.equal(subject(jwt,email), 'reviewer');
assert.equal(subject(jwt,jwt), '');
console.log('Route patterns, framing and subject extraction passed');
