"""
Confirmation gate for consequential actions.
Every tool marked requires_confirmation=True must pass through here.
Each action asks on its own — one yes never pre-authorises the next.
"""
import signal
from typing import Any


def _timeout_handler(signum, frame):
    raise TimeoutError


def request_confirmation(tool_name: str, inputs: dict[str, Any]) -> tuple[bool, str]:
    """
    Print what the tool intends to do and wait for y/n.
    Returns (approved: bool, reason: str).
    Times out to a safe default (deny) after config timeout.
    """
    try:
        import yaml
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f)
        timeout = cfg.get("confirmation_gate", {}).get("timeout_seconds", 30)
    except Exception:
        timeout = 30

    desc = _describe(tool_name, inputs)
    print(f"\n⚠  Jarvis wants to: {desc}")
    print(f"   Confirm? (y/n, {timeout}s timeout): ", end="", flush=True)

    # Timeout via SIGALRM (Unix only)
    try:
        signal.signal(signal.SIGALRM, _timeout_handler)
        signal.alarm(timeout)
        answer = input().strip().lower()
        signal.alarm(0)
    except TimeoutError:
        print("\n[timed out — action cancelled]")
        return False, "Confirmation timed out — action cancelled for safety."
    except Exception:
        return False, "Confirmation unavailable."

    if answer in ("y", "yes"):
        return True, "approved"
    return False, "User declined."


def _describe(tool_name: str, inputs: dict) -> str:
    if tool_name == "send_message":
        return f"send a message to {inputs.get('recipient', '?')}: \"{inputs.get('body', '')[:60]}\""
    if tool_name == "delete_file":
        return f"delete file: {inputs.get('path', '?')}"
    # Generic fallback
    input_summary = ", ".join(f"{k}={repr(v)}" for k, v in inputs.items())
    return f"run {tool_name}({input_summary})"
