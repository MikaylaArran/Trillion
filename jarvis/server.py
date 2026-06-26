"""
Local WebSocket server that bridges the Trillion HTML UI to the Jarvis backend.

Start with:  python3 main.py --server
Then open:   http://localhost:7800

Protocol (server → client JSON messages):
  {"type": "connected"}
  {"type": "status",     "state": "transcribing"|"thinking"|"speaking"|"idle"}
  {"type": "transcript", "text": "..."}         — what the mic heard
  {"type": "chunk",      "text": "..."}         — streamed reply chunk
  {"type": "reply",      "text": "..."}         — complete reply (for display)
  {"type": "tool",       "name": "..."}         — tool being called
  {"type": "error",      "message": "..."}

Protocol (client → server):
  binary message  — raw audio bytes (webm/opus from MediaRecorder)
  text "ping"     — keepalive
"""
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse

load_dotenv()

app = FastAPI()
ROOT = Path(__file__).parent.parent


@app.get("/")
def index():
    html_path = ROOT / "trillion-ui.html"
    if html_path.exists():
        return FileResponse(str(html_path))
    return HTMLResponse("<p>trillion-ui.html not found in project root.</p>", status_code=404)


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()

    from jarvis.core.history import History
    from jarvis.core.system_prompt import build as build_system_prompt
    from jarvis.core.agent import run_turn
    from jarvis.voice.stt import transcribe
    from jarvis.voice.tts import speak, stop as stop_tts
    from jarvis.heartbeat.inbox import Inbox
    from jarvis.heartbeat.loop import start as start_heartbeat

    history = History()
    inbox = Inbox()
    start_heartbeat(inbox)
    loop = asyncio.get_event_loop()

    await websocket.send_json({"type": "connected"})

    # Drain inbox on connect
    for notice in inbox.drain():
        await websocket.send_json({
            "type": "notice",
            "text": notice["text"],
            "importance": notice["importance"],
            "id": notice["id"],
        })

    try:
        while True:
            msg = await websocket.receive()

            # Keepalive ping
            if msg.get("text") == "ping":
                await websocket.send_json({"type": "pong"})

                # Drain inbox on each ping too
                for notice in inbox.drain():
                    await websocket.send_json({
                        "type": "notice",
                        "text": notice["text"],
                        "importance": notice["importance"],
                        "id": notice["id"],
                    })
                continue

            # Audio bytes from the browser mic
            audio_bytes = msg.get("bytes")
            if not audio_bytes:
                continue

            # Stop any ongoing TTS so the new turn can be heard
            stop_tts()

            # Transcribe
            await websocket.send_json({"type": "status", "state": "transcribing"})
            try:
                transcript = await loop.run_in_executor(None, transcribe, audio_bytes)
            except Exception as e:
                await websocket.send_json({"type": "error", "message": f"Transcription failed: {e}"})
                await websocket.send_json({"type": "status", "state": "idle"})
                continue

            if not transcript.strip():
                await websocket.send_json({"type": "transcript", "text": ""})
                await websocket.send_json({"type": "status", "state": "idle"})
                continue

            await websocket.send_json({"type": "transcript", "text": transcript})
            await websocket.send_json({"type": "status", "state": "thinking"})

            # Build system prompt fresh each turn (picks up new memory)
            system = build_system_prompt()

            # Collect streamed chunks and send each one
            reply_chunks: list[str] = []

            def on_chunk(text: str):
                reply_chunks.append(text)
                # Schedule send on the event loop from this sync thread
                asyncio.run_coroutine_threadsafe(
                    websocket.send_json({"type": "chunk", "text": text}),
                    loop,
                ).result()

            def on_tool(name: str):
                asyncio.run_coroutine_threadsafe(
                    websocket.send_json({"type": "tool", "name": name}),
                    loop,
                ).result()

            try:
                reply = await loop.run_in_executor(
                    None, run_turn, transcript, history, system,
                    on_chunk, on_tool,
                )
            except Exception as e:
                await websocket.send_json({"type": "error", "message": f"Agent error: {e}"})
                await websocket.send_json({"type": "status", "state": "idle"})
                continue

            await websocket.send_json({"type": "reply", "text": reply})

            # Speak — awaited so the speaking state stays accurate.
            # A new mic tap will call stop_tts() to interrupt mid-speech.
            if reply:
                await websocket.send_json({"type": "status", "state": "speaking"})
                try:
                    await loop.run_in_executor(None, speak, reply)
                except Exception as e:
                    print(f"[TTS error] {e}")

            await websocket.send_json({"type": "status", "state": "idle"})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass


def start(port: int = 7800):
    import uvicorn
    print(f"\nJarvis UI → http://localhost:{port}\n")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
