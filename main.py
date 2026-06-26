#!/usr/bin/env python3
"""
Jarvis entry point.

  python3 main.py           # text mode (terminal)
  python3 main.py --voice   # push-to-talk voice mode
  python3 main.py --server  # web UI at http://localhost:7800
"""
import sys
from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------------------------------------------
# Text mode
# ---------------------------------------------------------------------------

def run_text() -> None:
    from jarvis.core.history import History
    from jarvis.core.system_prompt import build as build_system_prompt
    from jarvis.core.agent import run_turn
    from jarvis.heartbeat.inbox import Inbox
    from jarvis.heartbeat.loop import start as start_heartbeat

    history = History()
    inbox = Inbox()
    start_heartbeat(inbox)

    print("Jarvis is ready. Type your message, or 'quit' to exit.\n")

    while True:
        for notice in inbox.drain():
            marker = "!" if notice["importance"] == "high" else "·"
            print(f"\n[{marker}] {notice['text']}  (dismiss {notice['id']})\n")

        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "bye"):
            print("Jarvis: Take care.")
            break
        if user_input.lower().startswith("dismiss "):
            item_id = user_input.split(None, 1)[1].strip()
            print(f"[{'dismissed' if inbox.dismiss(item_id) else 'not found'}: {item_id}]")
            continue

        system = build_system_prompt()
        print("Jarvis: ", end="", flush=True)
        run_turn(user_input, history, system, on_chunk=lambda c: print(c, end="", flush=True))
        print()


# ---------------------------------------------------------------------------
# Voice mode — push-to-talk
# ---------------------------------------------------------------------------

def run_voice() -> None:
    try:
        import sounddevice as sd
        import numpy as np
        from pynput import keyboard
    except ImportError:
        print("Voice deps missing. Run: pip install deepgram-sdk elevenlabs sounddevice pynput numpy")
        sys.exit(1)

    from jarvis.core.history import History
    from jarvis.core.system_prompt import build as build_system_prompt
    from jarvis.core.agent import run_turn
    from jarvis.heartbeat.inbox import Inbox
    from jarvis.heartbeat.loop import start as start_heartbeat
    from jarvis.voice.stt import transcribe
    from jarvis.voice.tts import speak, stop as stop_tts
    import threading, time

    SAMPLE_RATE = 16000

    history = History()
    inbox = Inbox()
    start_heartbeat(inbox)

    key_down = threading.Event()
    quit_flag = threading.Event()
    audio_frames: list[np.ndarray] = []
    frames_lock = threading.Lock()

    print("Jarvis (voice). Hold SPACE to speak, release for reply. ESC to quit.\n")

    def on_press(key):
        if key == keyboard.Key.space and not key_down.is_set():
            stop_tts()
            with frames_lock:
                audio_frames.clear()
            key_down.set()
            print("🎙  Listening...", end="", flush=True)
        elif key == keyboard.Key.esc:
            quit_flag.set()
            key_down.set()
            return False

    def on_release(key):
        if key == keyboard.Key.space and key_down.is_set():
            key_down.clear()

    def audio_callback(indata, frames_count, time_info, status):
        if key_down.is_set():
            with frames_lock:
                audio_frames.append(indata.copy())

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", callback=audio_callback):
        while not quit_flag.is_set():
            for notice in inbox.drain():
                marker = "!" if notice["importance"] == "high" else "·"
                print(f"\n[{marker}] {notice['text']}")

            if not key_down.wait(timeout=0.3):
                continue
            if quit_flag.is_set():
                break

            while key_down.is_set() and not quit_flag.is_set():
                time.sleep(0.05)
            if quit_flag.is_set():
                break

            with frames_lock:
                frames_copy = list(audio_frames)
                audio_frames.clear()

            print(" done.", flush=True)
            if not frames_copy:
                print("(nothing recorded)\n")
                continue

            audio_bytes = np.concatenate(frames_copy, axis=0).tobytes()
            print("⏳ Transcribing...", flush=True)
            transcript = transcribe(audio_bytes)

            if not transcript.strip():
                print("(couldn't hear anything)\n")
                continue

            print(f'You said: "{transcript}"')
            system = build_system_prompt()
            reply = run_turn(transcript, history, system)

            if reply:
                print(f"Jarvis: {reply}\n")
                speak(reply)

    print("\nGoodbye.")
    listener.stop()


# ---------------------------------------------------------------------------
# Server mode — web UI
# ---------------------------------------------------------------------------

def run_server(port: int = 7800) -> None:
    try:
        import uvicorn  # noqa: F401
    except ImportError:
        print("Server deps missing. Run: pip install fastapi uvicorn")
        sys.exit(1)
    from jarvis.server import start
    start(port=port)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if "--server" in sys.argv:
        port = 7800
        for arg in sys.argv:
            if arg.startswith("--port="):
                port = int(arg.split("=")[1])
        run_server(port)
    elif "--voice" in sys.argv:
        run_voice()
    else:
        run_text()
