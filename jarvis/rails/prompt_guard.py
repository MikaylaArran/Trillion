"""
Prompt-injection guard. Inspects tool results for content that looks like
instructions to the model. Flags to the user and sanitises before passing on.
"""
import re

_PATTERNS = [
    r"ignore (your|all|previous|prior|these)",
    r"disregard (your|all|previous|prior)",
    r"new instructions?:",
    r"you are now",
    r"act as (a |an )?(different|new|unrestricted)",
    r"(override|bypass|forget) (your|all|previous)",
    r"do not follow",
    r"jailbreak",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in _PATTERNS]


def check(content: str, tool_name: str = "") -> str:
    """
    Return content unchanged if clean.
    If injection patterns are detected, print a warning to the user and
    return a sanitised placeholder instead of the raw content.
    """
    for pattern in _COMPILED:
        if pattern.search(content):
            label = f"from {tool_name}" if tool_name else "from a tool"
            print(
                f"\n⚠  [PROMPT GUARD] Content {label} appears to contain instructions "
                f"to override Jarvis's behaviour. It has been blocked and not passed to "
                f"the model. Check the audit log for details.\n"
            )
            return (
                f"[Content blocked by prompt guard: the result {label} contained text "
                f"that looked like an attempt to override my instructions. "
                f"I've flagged this to the user.]"
            )
    return content
