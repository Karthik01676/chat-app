from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import SessionLocal, engine, Base
from models import Message, User
from auth import hash_password, verify_password, create_token, decode_token

Base.metadata.create_all(bind=engine)

app = FastAPI()

# Lets the test page (opened from a file) call this API. We will restrict it later.
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

connected_users = {}


class Credentials(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/signup")
def signup(creds: Credentials):
    db = SessionLocal()
    try:
        if db.query(User).filter(User.username == creds.username).first():
            raise HTTPException(status_code=400, detail="Username already taken")
        db.add(User(username=creds.username,
                    password_hash=hash_password(creds.password)))
        db.commit()
        return {"message": "Account created"}
    finally:
        db.close()


@app.post("/login")
def login(creds: Credentials):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == creds.username).first()
        if not user or not verify_password(creds.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Wrong username or password")
        return {"token": create_token(user.username)}
    finally:
        db.close()


@app.get("/messages/{other}")
def history(other: str, token: str):
    me = decode_token(token)
    if me is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    db = SessionLocal()
    try:
        msgs = (
            db.query(Message)
            .filter(
                ((Message.sender == me) & (Message.receiver == other))
                | ((Message.sender == other) & (Message.receiver == me))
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


@app.websocket("/ws")
async def chat(websocket: WebSocket, token: str = ""):
    username = decode_token(token)
    if username is None:
        await websocket.close(code=1008)    # reject: not logged in
        return

    await websocket.accept()
    connected_users[username] = websocket
    print(username, "connected")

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

            db = SessionLocal()
            db.add(Message(sender=username, receiver=receiver,
                           text=text, delivered=is_online))
            db.commit()
            db.close()

            if is_online:
                await connected_users[receiver].send_json({
                    "from": username,
                    "text": text,
                })

    except WebSocketDisconnect:
        connected_users.pop(username, None)
        print(username, "disconnected")

from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

from pathlib import Path
from fastapi.staticfiles import StaticFiles

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
