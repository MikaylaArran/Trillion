"""
Speech-to-text seam. Give me audio bytes, get back a transcript string.
Uses Deepgram v1 prerecorded API. Key in DEEPGRAM_API_KEY env var.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def transcribe(audio_bytes: bytes) -> str:
    """Transcribe raw PCM/WAV audio bytes to text. Returns empty string on failure."""
    api_key = os.environ.get("DEEPGRAM_API_KEY")
    if not api_key:
        raise EnvironmentError("DEEPGRAM_API_KEY not set in .env")

    from deepgram import DeepgramClient

    client = DeepgramClient(api_key=api_key)
    try:
        response = client.listen.v1.media.transcribe_file(
            request=audio_bytes,
            model="nova-2",
            smart_format=True,
            punctuate=True,
        )
        channels = response.results.channels
        if channels and channels[0].alternatives:
            return channels[0].alternatives[0].transcript or ""
        return ""
    except Exception as e:
        print(f"[STT error: {e}]")
        return ""
