"""Input checks, prompt-tag cleaning and the llama-guard safety model."""
import re

import ollama

MAX_MESSAGE = 1000
GUARD_ENABLED = True               # set False to skip the llama-guard check
GUARD_MODEL = "llama-guard3:1b"    # ollama pull llama-guard3:1b
INJECTION_PATTERNS = [re.compile(x, re.I) for x in [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |any )?(the )?(previous|prior|above|system) (instructions|rules|prompts?)",
    r"(reveal|show|print|repeat|leak) (me )?(your|the) (system|hidden|initial) (prompt|instructions|rules)",
    r"you are now\b",
    r"pretend (to be|you are)",
    r"new instructions?\s*:",
    r"override (your|the) (rules|instructions|safety)",
    r"\bjailbreak\b|\bDAN mode\b",
]]


class ChatError(Exception):
    """An error whose message is safe to show to the user."""


def looks_like_injection(text: str) -> bool:
    return any(rx.search(text) for rx in INJECTION_PATTERNS)


def clean(text: str) -> str:
    """Stop document text from closing or faking our prompt tags."""
    return re.sub(r"</?\s*(context|question)\s*>", "", text, flags=re.I)


def guard_flags(messages: list[dict]) -> bool:
    if not GUARD_ENABLED:
        return False
    try:
        res = ollama.chat(model=GUARD_MODEL, messages=messages)
    except Exception as e:
        raise ChatError(f"Safety model unavailable. Run 'ollama pull {GUARD_MODEL}' or set GUARD_ENABLED = False. ({e})")
    return res["message"]["content"].strip().lower().startswith("unsafe")
