from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

# Who is online right now: {"alice": <connection>, "bob": <connection>}
connected_users = {}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws/{username}")
async def chat(websocket: WebSocket, username: str):
    await websocket.accept()
    connected_users[username] = websocket
    print(username, "connected")

    try:
        while True:
            data = await websocket.receive_json()
            receiver = data["to"]

            if receiver in connected_users:
                await connected_users[receiver].send_json({
                    "from": username,
                    "text": data["text"],
                })
            else:
                print(receiver, "is offline")

    except WebSocketDisconnect:
        del connected_users[username]
        print(username, "disconnected")
