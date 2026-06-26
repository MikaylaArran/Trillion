def _remember(key: str, value: str) -> str:
    from jarvis.memory.store import save
    save(key, value)
    return f"Remembered: {key} = {value}"


def _forget(key: str) -> str:
    from jarvis.memory.store import delete
    removed = delete(key)
    return f"Forgot '{key}'." if removed else f"No memory found for '{key}'."


def _register() -> None:
    from jarvis.tools.registry import register

    register(
        name="remember_fact",
        description=(
            "Store a fact about the user or their preferences so you can recall it "
            "in future conversations. Use whenever the user asks you to remember something, "
            "or when you learn something important about them."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Short label for this fact, e.g. 'user_name' or 'preferred_language'.",
                },
                "value": {
                    "type": "string",
                    "description": "The fact to remember.",
                },
            },
            "required": ["key", "value"],
        },
        fn=_remember,
        requires_confirmation=False,
    )

    register(
        name="forget_fact",
        description=(
            "Delete a previously stored fact. Use when the user asks you to forget something."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "The key of the fact to delete.",
                },
            },
            "required": ["key"],
        },
        fn=_forget,
        requires_confirmation=False,
    )


_register()
