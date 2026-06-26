"""
Text-to-speech seam.

Priority:
  1. ElevenLabs (if ELEVENLABS_API_KEY is valid) — speaks via afplay (macOS)
  2. macOS `say` built-in — always available, no key needed

Call speak(text) to play audio. Call stop() from any thread to interrupt.
"""
import io
import os
import platform
import subprocess
import tempfile
import threading
import time

from dotenv import load_dotenv

load_dotenv()

_stop_event = threading.Event()
_playing_lock = threading.Lock()
_current_proc: subprocess.Popen | None = None


def stop() -> None:
    """Interrupt playback immediately."""
    _stop_event.set()
    global _current_proc
    if _current_proc and _current_proc.poll() is None:
        _current_proc.terminate()


def is_playing() -> bool:
    return _playing_lock.locked()


def _load_voice_id() -> str:
    try:
        import yaml
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f)
        return cfg.get("voice", {}).get("elevenlabs_voice_id", "21m00Tcm4TlvDq8ikWAM")
    except Exception:
        return "21m00Tcm4TlvDq8ikWAM"


def _play_file(path: str) -> None:
    """Play an audio file via afplay (macOS) and respect stop()."""
    global _current_proc
    _current_proc = subprocess.Popen(
        ["afplay", path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    while _current_proc.poll() is None:
        if _stop_event.is_set():
            _current_proc.terminate()
            return
        time.sleep(0.05)


def _speak_elevenlabs(text: str) -> bool:
    """Try ElevenLabs. Returns True on success, False on auth/API failure."""
    api_key = os.environ.get("ELEVENLABS_API_KEY", "")
    if not api_key:
        return False

    try:
        from elevenlabs.client import ElevenLabs
        client = ElevenLabs(api_key=api_key)
        voice_id = _load_voice_id()

        audio_iter = client.text_to_speech.stream(
            voice_id=voice_id,
            text=text,
            model_id="eleven_turbo_v2",
        )

        buf = io.BytesIO()
        for chunk in audio_iter:
            if _stop_event.is_set():
                return True
            buf.write(chunk)

        if _stop_event.is_set():
            return True

        mp3_bytes = buf.getvalue()
        if not mp3_bytes:
            return False

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(mp3_bytes)
            tmp = f.name

        try:
            _play_file(tmp)
        finally:
            try:
                os.unlink(tmp)
            except Exception:
                pass

        return True

    except Exception as e:
        # Quietly fall through on auth errors; print on unexpected errors
        err = str(e).lower()
        if "invalid_api_key" in err or "401" in err or "unauthorized" in err:
            print("[TTS] ElevenLabs key invalid — using macOS say as fallback.")
        else:
            print(f"[TTS] ElevenLabs error: {e}")
        return False


def _speak_macos_say(text: str) -> None:
    """Fallback: macOS built-in `say` command."""
    global _current_proc
    _current_proc = subprocess.Popen(
        ["say", "-r", "190", text],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    while _current_proc.poll() is None:
        if _stop_event.is_set():
            _current_proc.terminate()
            return
        time.sleep(0.05)


def speak(text: str) -> None:
    """
    Synthesise and play text aloud.
    Tries ElevenLabs first; falls back to macOS `say`.
    Blocks until playback finishes or stop() is called.
    """
    if not text.strip():
        return

    _stop_event.clear()

    with _playing_lock:
        # Try ElevenLabs
        if _speak_elevenlabs(text):
            return

        if _stop_event.is_set():
            return

        # Fallback to macOS say
        if platform.system() == "Darwin":
            _speak_macos_say(text)
        else:
            print(f"[TTS] No audio driver available. Reply: {text}")
