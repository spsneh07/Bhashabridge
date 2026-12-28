"""One HTTP/1 request per TLS connection (keepalive_timeout 0)."""
import asyncio


async def pump(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()


async def relay(client, downstream):
    upstream = None
    tasks = []
    try:
        if downstream.get_extra_info("peername")[0] != "172.29.1.2":
            return
        async with asyncio.timeout(9.7):
            server, upstream = await asyncio.open_connection("127.0.0.1", 8444)
            tasks = [asyncio.create_task(pump(client, upstream)),
                     asyncio.create_task(pump(server, downstream))]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except TimeoutError:
        downstream.transport.abort()
    except OSError:
        pass
    finally:
        for task in tasks:
            task.cancel()
        if upstream:
            upstream.transport.abort()
        downstream.close()
        await asyncio.gather(*tasks, return_exceptions=True)


async def main():
    server = await asyncio.start_server(relay, "172.29.1.3", 8443)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
