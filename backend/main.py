from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from database import SessionLocal, engine, Base
from models import Message

Base.metadata.create_all(bind=engine)   # creates the table if it doesn't exist

app = FastAPI()
connected_users = {}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/messages/{user1}/{user2}")
def history(user1: str, user2: str):
    db = SessionLocal()
    try:
        msgs = (
            db.query(Message)
            .filter(
                ((Message.sender == user1) & (Message.receiver == user2))
                | ((Message.sender == user2) & (Message.receiver == user1))
            )
            .order_by(Message.id)
            .all()
        )
        return [
            {"from": m.sender, "to": m.receiver, "text": m.text,
             "time": m.created_at.isoformat()}
            for m in msgs
        ]
    finally:
        db.close()


@app.websocket("/ws/{username}")
async def chat(websocket: WebSocket, username: str):
    await websocket.accept()
    connected_users[username] = websocket
    print(username, "connected")

    # 1. Send messages that arrived while this user was offline
    db = SessionLocal()
    pending = (
        db.query(Message)
        .filter(Message.receiver == username, Message.delivered == False)
        .order_by(Message.id)
        .all()
    )
    for m in pending:
        await websocket.send_json({"from": m.sender, "text": m.text})
        m.delivered = True
    db.commit()
    db.close()

    try:
        while True:
            data = await websocket.receive_json()
            receiver = data["to"]
            text = data["text"]
            is_online = receiver in connected_users

            # 2. Save every message in the database
            db = SessionLocal()
            db.add(Message(sender=username, receiver=receiver,
                           text=text, delivered=is_online))
            db.commit()
            db.close()

            # 3. If the receiver is online, push it to them now
            if is_online:
                await connected_users[receiver].send_json({
                    "from": username,
                    "text": text,
                })

    except WebSocketDisconnect:
        connected_users.pop(username, None)
        print(username, "disconnected")
