"""Language selection for both the Qt UI and worker-generated messages."""
from __future__ import annotations

from collections.abc import Iterable

LANGUAGES = ("system", "zh", "en")
_language = "zh"


def preferred_language(preferences: Iterable[str]) -> str:
    for name in preferences:
        code = name.replace("_", "-").split("-", 1)[0].lower()
        if code in ("zh", "en"):
            return code
    return "en"


def set_language(language: str, preferences: Iterable[str] = ()) -> None:
    global _language
    _language = language if language in ("zh", "en") else preferred_language(preferences)


def tr(chinese: str, english: str) -> str:
    return english if _language == "en" else chinese
