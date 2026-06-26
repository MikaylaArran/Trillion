"""
Tool registry. Add capabilities by calling register() with a tool definition.
The model sees schema_list() each turn and decides when to call a tool.
"""
from __future__ import annotations
from typing import Callable

_registry: dict[str, dict] = {}


def register(
    name: str,
    description: str,
    input_schema: dict,
    fn: Callable,
    requires_confirmation: bool = False,
) -> None:
    _registry[name] = {
        "description": description,
        "input_schema": input_schema,
        "fn": fn,
        "requires_confirmation": requires_confirmation,
    }


def schema_list() -> list[dict]:
    """Return the Anthropic-format tools array for the current turn."""
    return [
        {
            "name": name,
            "description": defn["description"],
            "input_schema": defn["input_schema"],
        }
        for name, defn in _registry.items()
    ]


def run_tool(name: str, inputs: dict) -> str:
    """
    Execute a tool by name. Checks confirmation gate for consequential tools.
    Returns a plain-language string that goes back to the model as tool_result content.
    """
    if name not in _registry:
        return f"Unknown tool '{name}'."

    defn = _registry[name]

    if defn["requires_confirmation"]:
        from jarvis.rails.gate import request_confirmation
        approved, reason = request_confirmation(name, inputs)
        if not approved:
            return f"Action cancelled: {reason}"

    try:
        result = defn["fn"](**inputs)
        # Prompt-injection guard on any string result
        from jarvis.rails.prompt_guard import check
        return check(str(result), tool_name=name)
    except TypeError as e:
        return f"Tool '{name}' received unexpected inputs: {e}"
    except Exception as e:
        return f"Tool '{name}' failed: {e}"


# Import tool modules so they self-register on import
import jarvis.tools.datetime_tool  # noqa: E402, F401
import jarvis.tools.web_search    # noqa: E402, F401
import jarvis.tools.memory_tools  # noqa: E402, F401
