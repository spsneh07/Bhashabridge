"""Synthetic web peer and raw TLS driver for rehearse.py only."""
import asyncio
import base64
import json
import socket
import ssl
import sys
import time

path = "/api/offline-demo"
slow = path + "?topic=osmosis&lang=hi"


async def web(reader, writer):
    request = await reader.readuntil(b"\r\n\r\n")
    if slow.encode() in request:
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 99999\r\n\r\n")
        while True:
            writer.write(b"x")
            try:
                if not await asyncio.wait_for(reader.read(1), .2):
                    break
            except TimeoutError:
                continue
            except ConnectionError:
                break
        print(time.monotonic(), flush=True)
    else:
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
    writer.close()


async def serve():
    server = await asyncio.start_server(web, "172.29.2.3", 3000)
    await server.serve_forever()


def send(person, ip, extra="", target=path):
    payload = json.dumps(dict(sub=str(person), exp=int(time.time()) + 60)).encode()
    token = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    raw = (f"GET {target} HTTP/1.1\r\nHost: demo.example.invalid\r\n"
           f"CF-Connecting-IP: 192.0.2.{ip}\r\nCf-Access-Jwt-Assertion: x.{token}.x\r\n"
           f"{extra}\r\n")
    sock = context.wrap_socket(socket.create_connection(("172.29.1.3", 8443), 12),
                               server_hostname="proxy.internal")
    sock.sendall(raw.encode())
    return sock


def check(label, actual, expected):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual} expected {expected}")
    print(label, actual, flush=True)


def status(*args):
    with send(*args) as sock:
        return int(sock.recv(1024).split()[1])


def hold(person, ip):
    sock = send(person, ip, "", slow)
    data = b""
    while b"\r\n\r\nx" not in data:
        block = sock.recv(1024)
        if not block:
            raise RuntimeError(data[:16])
        data += block
    return sock


def run():
    for i, (headers, expected) in enumerate([
        ("Content-Length: 0\r\n", 200),
        ("Content-Length: 0\r\ncontent-length: 0\r\n", 400),
        ("Content-Length: 0\r\nContent-Length: 1\r\n", 400),
        ("Transfer-Encoding: chunked\r\nContent-Length: 0\r\n", 400),
        ("Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked\r\n", 400),
        ("Transfer-Encoding: chunked\r\n\r\n0\r\n", 413),
        ("Content-Length: 1\r\n\r\nx", 413),
        ("CF-Connecting-IP: 192.0.2.90\r\n", 400),
        ("Cf-Access-Jwt-Assertion: bogus\r\n", 403),
    ], 1):
        check(f"raw{i}", status(i, i, headers), expected)

    held = [hold(20, 20), hold(20, 21)]
    time.sleep(2.1)  # Refill rate bucket before testing concurrent limit.
    check("reviewer", status(20, 22), 429)
    held.extend(hold(i, i) for i in range(30, 44))
    check("global", status(44, 44), 429)
    for sock in held:
        sock.close()
    time.sleep(.3)
    check("released", status(45, 45), 200)
    start = time.monotonic()
    accepted = {"person": 0, "ip": 0}
    for i in range(62):
        time.sleep(max(0, start + i + .25 - time.monotonic()))
        for axis, pair in (("person", (60, 100+i)), ("ip", (100+i, 90))):
            code = status(*pair)
            if code not in (200, 429):
                raise ValueError(code)
            accepted[axis] += int(code == 200)
            if abs(accepted[axis] - min(i+1, 2 + i//2)) > 1:
                raise ValueError("Rate bucket outside tolerance")
    for axis, count in accepted.items():
        check(axis, count, 32)

    start = time.monotonic()
    with hold(99, 99) as sock:
        chunks = 0
        try:
            while sock.recv(1024):
                chunks += 1
        except ConnectionResetError:
            pass
    elapsed = time.monotonic() - start
    check("deadline", 9.5 < elapsed < 10 and chunks >= 40, True)
    print(f"elapsed={elapsed:.3f} chunks={chunks}")


if __name__ == "__main__":
    if sys.argv[1] == "web":
        asyncio.run(serve())
    elif sys.argv[1] == "outsider":
        for port in (8443, 8444):
            try:
                with socket.create_connection(("172.29.1.3", port), 2) as sock:
                    with ssl.create_default_context(cafile="/origin.crt").wrap_socket(
                            sock, server_hostname="proxy.internal"):
                        raise RuntimeError("Direct TLS bypass")
            except (ConnectionRefusedError, ConnectionResetError, ssl.SSLEOFError):
                print("blocked", port)
    else:
        context = ssl.create_default_context(cafile="/origin.crt")
        run()
