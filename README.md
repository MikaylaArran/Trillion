# Trillion — Build Your Own Voice-First AI Assistant

A voice-first AI assistant you can run on your laptop. Talk to it out loud, watch it think, hear it answer. Built in Python with a browser UI.

**What it can do out of the box:**
- Hold a conversation and remember context within a session
- Search the web in real time (DuckDuckGo, no key needed)
- Remember things about you across restarts
- Tell you the time and date
- Reach out to you proactively (heartbeat loop)
- Confirm before doing anything consequential

---

## Demo

> "What's the weather like in Cape Town?"
> "Remember my name is Mikayla."
> "What did I just tell you?" *(after a restart)*

---

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/MikaylaArran/Trillion.git
cd Trillion
pip install -r requirements.txt
```

### 2. Set your API keys

```bash
cp .env.example .env
```

Open `.env` and fill in:

```
ANTHROPIC_API_KEY=sk-ant-...       # required — get at console.anthropic.com
DEEPGRAM_API_KEY=...               # required for voice — get at deepgram.com (free tier)
ELEVENLABS_API_KEY=...             # optional — get at elevenlabs.io (free tier)
                                   # if missing, falls back to macOS built-in voice
```

### 3. Run

**Web UI (recommended):**
```bash
python3 main.py --server
```
Open `http://localhost:7800` — tap the mic button or hold `Space` to speak.

**Terminal text mode:**
```bash
python3 main.py
```

**Terminal push-to-talk:**
```bash
python3 main.py --voice
# Hold Space to record, release to send. ESC to quit.
```

---

## How it works

```
Browser mic  →  Deepgram (speech-to-text)
                     ↓
              Claude (claude-sonnet-4-6)
              + tool registry (web search, memory, datetime…)
                     ↓
            ElevenLabs / macOS say (text-to-speech)
                     ↓
             Browser speakers + UI
```

The architecture is layered — each piece is independently replaceable:

| Layer | File | Swap it by… |
|---|---|---|
| Brain / model | `jarvis/core/brain.py` | Changing the model name in `config.yaml` |
| STT | `jarvis/voice/stt.py` | Replacing the `transcribe()` function |
| TTS | `jarvis/voice/tts.py` | Replacing the `speak()` function |
| Tools | `jarvis/tools/` | Adding a new file + calling `register()` |
| UI | `trillion-ui.html` | Any HTML/JS — WebSocket protocol is tiny |

---

## Adding your own tools

Create a file in `jarvis/tools/` and call `register()`:

```python
# jarvis/tools/my_tool.py

def _do_thing(query: str) -> str:
    return f"Result for: {query}"

from jarvis.tools.registry import register
register(
    name="my_tool",
    description="Use this to do the thing when the user asks for X.",
    input_schema={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    fn=_do_thing,
    requires_confirmation=False,   # set True for anything irreversible
)
```

The model will call it automatically when appropriate. That's it.

---

## Safety

- **Confirmation gate:** any tool marked `requires_confirmation=True` pauses and asks before running. Default list: send message, spend money, delete data, change settings.
- **Prompt injection guard:** content from the web is checked for instruction-hijacking patterns before being passed to the model.
- **Audit log:** every tool call is logged to `jarvis/audit.log`.
- **Kill switch:** set `heartbeat_paused: true` in `config.yaml` to stop all proactive behaviour instantly.

---

## Project structure

```
Trillion/
├── main.py                  # entry point
├── config.yaml              # all tuneable settings
├── trillion-ui.html         # browser UI
├── AGENT.md                 # assistant spec / living doc
├── jarvis/
│   ├── core/
│   │   ├── brain.py         # Anthropic SDK seam (only file that imports it)
│   │   ├── agent.py         # shared turn loop
│   │   ├── history.py       # conversation history
│   │   └── system_prompt.py # prompt builder + memory injection
│   ├── tools/
│   │   ├── registry.py      # add tools here
│   │   ├── web_search.py
│   │   ├── datetime_tool.py
│   │   └── memory_tools.py
│   ├── memory/
│   │   ├── store.py         # durable fact store
│   │   └── facts/           # one JSON file per remembered fact
│   ├── voice/
│   │   ├── stt.py           # Deepgram seam
│   │   └── tts.py           # ElevenLabs + macOS fallback
│   ├── heartbeat/
│   │   ├── loop.py          # background proactive loop
│   │   ├── checks.py        # scheduled check functions
│   │   └── inbox.py         # notice queue
│   ├── rails/
│   │   ├── gate.py          # confirmation gate
│   │   ├── audit.py         # action log
│   │   └── prompt_guard.py  # injection detection
│   └── server.py            # FastAPI WebSocket server
└── requirements.txt
```

---

## Requirements

- Python 3.11+
- macOS (for push-to-talk voice mode; web UI works on any OS)
- API keys: Anthropic (required), Deepgram (voice), ElevenLabs (optional)

---

## Built with

- [Anthropic Claude](https://anthropic.com) — the brain
- [Deepgram](https://deepgram.com) — speech-to-text
- [ElevenLabs](https://elevenlabs.io) — text-to-speech
- [FastAPI](https://fastapi.tiangolo.com) — WebSocket server
- Canvas 2D — orb animation

---

Built by [@MikaylaArran](https://github.com/MikaylaArran)
