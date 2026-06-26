from datetime import datetime


def _get_datetime(timezone: str = "local") -> str:
    now = datetime.now()
    return now.strftime(f"%A, %B %d %Y at %I:%M %p (local time)")


def _register() -> None:
    from jarvis.tools.registry import register
    register(
        name="get_datetime",
        description="Get the current date and time. Use whenever the user asks what day or time it is.",
        input_schema={
            "type": "object",
            "properties": {},
            "required": [],
        },
        fn=_get_datetime,
        requires_confirmation=False,
    )


_register()
