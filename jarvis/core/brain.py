"""
Provider seam. The only file that imports anthropic directly.
Everything else calls send_turn() and never touches the SDK.
"""
import os
from collections.abc import Generator

import anthropic
from dotenv import load_dotenv

load_dotenv()

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY not set. Copy .env.example → .env and add your key."
            )
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def _load_model() -> str:
    try:
        import yaml
        with open("config.yaml") as f:
            return yaml.safe_load(f).get("model", "claude-sonnet-4-6")
    except Exception:
        return "claude-sonnet-4-6"


def send_turn(
    system: str,
    history: list[dict],
    tools: list[dict] | None = None,
) -> Generator[str | dict, None, None]:
    """
    Stream a single conversation turn.

    Yields:
      - str chunks as the assistant writes text
      - dict {"type": "tool_use", "id": ..., "name": ..., "input": ...}
        when the model wants to call a tool

    The caller is responsible for appending turns to history and,
    for tool calls, appending tool_result blocks and calling again.
    """
    client = _get_client()
    model = _load_model()

    kwargs: dict = dict(
        model=model,
        max_tokens=4096,
        system=system,
        messages=history,
    )
    if tools:
        kwargs["tools"] = tools

    try:
        with client.messages.stream(**kwargs) as stream:
            for event in stream:
                if hasattr(event, "type"):
                    if event.type == "content_block_delta":
                        delta = event.delta
                        if hasattr(delta, "text"):
                            yield delta.text
                    elif event.type == "content_block_start":
                        block = event.content_block
                        if block.type == "tool_use":
                            # Collect the full tool call — input arrives via deltas
                            pass
            # After streaming, pull the final message for tool calls
            final = stream.get_final_message()
            for block in final.content:
                if block.type == "tool_use":
                    yield {
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    }
    except anthropic.APIConnectionError:
        yield "\n[Jarvis: I couldn't reach the server — check your connection and try again.]"
    except anthropic.AuthenticationError:
        yield "\n[Jarvis: API key issue — check your .env file.]"
    except anthropic.RateLimitError:
        yield "\n[Jarvis: Rate limit hit — give it a moment and try again.]"
    except anthropic.APIStatusError as e:
        yield f"\n[Jarvis: Something went wrong ({e.status_code}). Try again.]"
