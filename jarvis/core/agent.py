"""
Shared agent loop — text in, text out.
Used by text mode, voice mode, and the web server.
"""
from collections.abc import Callable


def run_turn(
    user_text: str,
    history,
    system: str,
    on_chunk: Callable[[str], None] | None = None,
    on_tool: Callable[[str], None] | None = None,
) -> str:
    """
    Run one full agent turn, handling any number of tool calls.

    Args:
        user_text:  The user's input for this turn.
        history:    A History instance (mutated in place).
        system:     The system prompt string.
        on_chunk:   Called with each streamed text chunk (optional).
        on_tool:    Called with the tool name just before it runs (optional).

    Returns:
        The complete assistant reply as a string.
    """
    from jarvis.core.brain import send_turn
    from jarvis.tools.registry import schema_list, run_tool
    from jarvis.rails.audit import log_tool_call

    history.add_user(user_text)
    assistant_text = ""

    while True:
        tool_calls: list[dict] = []
        text_chunks: list[str] = []

        for chunk in send_turn(system, history.as_list(), schema_list()):
            if isinstance(chunk, str):
                if on_chunk:
                    on_chunk(chunk)
                text_chunks.append(chunk)
            elif isinstance(chunk, dict) and chunk.get("type") == "tool_use":
                tool_calls.append(chunk)

        if text_chunks:
            assistant_text = "".join(text_chunks)

        if not tool_calls:
            break

        tool_results = []
        for call in tool_calls:
            if on_tool:
                on_tool(call["name"])
            result = run_tool(call["name"], call["input"])
            log_tool_call(call["name"], call["input"], result)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": call["id"],
                "content": result,
            })

        content_blocks: list[dict] = []
        if assistant_text:
            content_blocks.append({"type": "text", "text": assistant_text})
        for call in tool_calls:
            content_blocks.append({
                "type": "tool_use",
                "id": call["id"],
                "name": call["name"],
                "input": call["input"],
            })
        history.add_raw({"role": "assistant", "content": content_blocks})
        history.add_raw({"role": "user", "content": tool_results})
        assistant_text = ""

    if assistant_text:
        history.add_assistant(assistant_text)

    return assistant_text
