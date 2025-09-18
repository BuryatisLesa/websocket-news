import asyncio
from aiohttp import web, WSMsgType

# для проверки рассылки:
#Invoke-RestMethod -Uri "http://localhost:8080/news" -Method Post -Body (@{ text = "Привет из PowerShell!" } | ConvertTo-Json) -ContentType "application/json"

# список подключённых клиентов
clients = set()

async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    clients.add(ws)
    print("Клиент подключился:", request.remote)

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                # здесь можно обрабатывать сообщения от клиента, если нужно
                pass
            elif msg.type == WSMsgType.ERROR:
                print(f"Ошибка в WebSocket: {ws.exception()}")
    finally:
        clients.remove(ws)
        print("Клиент отключился")

    return ws


async def news_handler(request):
    """
    POST /news
    Ожидает JSON вида {"text": "новость..."}
    """
    data = await request.json()
    text = data.get("text", "")

    # Рассылаем всем подключённым клиентам
    for ws in list(clients):
        if not ws.closed:
            await ws.send_str(text)

    return web.json_response({"status": "ok"})


async def index(request):
    return web.FileResponse("index.html")


async def ping_loop():
    while True:
        await asyncio.sleep(10)
        dead = []
        for ws in list(clients):
            if ws.closed:
                dead.append(ws)
            else:
                try:
                    await ws.ping()
                except Exception:
                    dead.append(ws)
        for ws in dead:
            clients.discard(ws)


def main():
    app = web.Application()
    app.add_routes([
        web.get("/", index),
        web.get("/ws", websocket_handler),
        web.post("/news", news_handler),
    ])

    loop = asyncio.get_event_loop()
    loop.create_task(ping_loop())
    web.run_app(app, port=8080)


if __name__ == "__main__":
    main()
