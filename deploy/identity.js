// Only cloudflared may supply this assertion. It verifies signature, issuer and AUD.
function subject(r) {
    const tokens = r.rawHeadersIn.filter(h => h[0].toLowerCase() === 'cf-access-jwt-assertion');
    if (tokens.length !== 1) return '';
    try {
        const parts = tokens[0][1].split('.');
        if (parts.length !== 3 || !parts[2]) return '';
        const claims = JSON.parse(Buffer.from(parts[1], 'base64url').toString());
        return typeof claims.sub === 'string' && /^[A-Za-z0-9_-]{1,128}$/.test(claims.sub)
            && claims.exp > Date.now()/1000 ? claims.sub : '';
    } catch (_) {
        return '';
    }
}

function framing(r) {
    if (r.rawHeadersIn.filter(h => h[0].toLowerCase() === 'cf-connecting-ip').length > 1) return 'override';
    let size = 2;
    for (let i = 0; i < r.rawHeadersIn.length; i++) {
        const h = r.rawHeadersIn[i];
        const key = h[0], value = h[1];
        size += key.length + value.length + 4;
        if (/^(transfer-encoding|expect|upgrade|trailer)$/i.test(key)
            || (/^content-length$/i.test(key) && value !== '0')) return 'body';
        if (/^(x-http-method(-override)?|x-method-override)$/i.test(key)) return 'override';
    }
    return size > 8192 ? 'large' : 'ok';
}

export default {subject, framing};
