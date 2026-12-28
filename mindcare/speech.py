"""Optional read-aloud via gTTS.

gTTS is **not** local: it sends the text to Google's Translate text-to-speech
endpoint. Nothing here may run without an explicit, per-use decision by the
user, and the UI must state the transfer in plain words before asking.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from . import languages

EXTERNAL_NOTICE = (
    "Read-aloud sends the text below to Google's text-to-speech service over "
    "the internet. Nothing else in this app leaves the machine it runs on. If "
    "you would rather not send it, skip this — the text stays on the page "
    "either way."
)


class SpeechUnavailable(Exception):
    """Read-aloud cannot be offered (missing library, unsupported language)."""


class SpeechFailed(Exception):
    """The service was reachable but the request did not succeed."""


@dataclass(frozen=True)
class SpeechResult:
    audio: bytes
    language_code: str


MAX_SPEECH_CHARS = 1000


def can_speak(language_code: str) -> bool:
    """True when we have an acceptable voice for this app language."""
    try:
        lang = languages.get(language_code)
    except KeyError:
        return False
    return lang.gtts_code is not None


def unsupported_reason(language_code: str) -> str:
    try:
        lang = languages.get(language_code)
    except KeyError:
        return "Read-aloud is only available for the languages this app supports."
    if lang.gtts_code is None:
        return (
            f"Read-aloud is turned off for {lang.english_name} because there "
            "is no voice that reads it accurately. Reading it with an English "
            "or Hindi voice would mangle it, so we do not offer it."
        )
    return ""


def synthesize(text: str, language_code: str, timeout: int = 15,
               factory=None) -> SpeechResult:
    """Produce speech audio **in memory** — no file is written to disk.

    ``factory`` is injected in tests; by default ``gtts.gTTS`` is used.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        raise SpeechUnavailable("There is nothing to read aloud.")
    if len(cleaned) > MAX_SPEECH_CHARS:
        raise SpeechUnavailable(
            f"That is longer than {MAX_SPEECH_CHARS} characters. Read-aloud is "
            "limited to short passages."
        )
    if not can_speak(language_code):
        raise SpeechUnavailable(unsupported_reason(language_code))

    gtts_code = languages.get(language_code).gtts_code

    if factory is None:
        try:
            from gtts import gTTS
        except ImportError as exc:  # pragma: no cover - env dependent
            raise SpeechUnavailable(
                "Read-aloud is not installed on this machine."
            ) from exc
        factory = gTTS

    import io

    buffer = io.BytesIO()
    try:
        speaker = factory(text=cleaned, lang=gtts_code, timeout=timeout)
    except TypeError:
        # Older gTTS releases do not accept a timeout argument.
        speaker = factory(text=cleaned, lang=gtts_code)
    try:
        speaker.write_to_fp(buffer)
    except Exception as exc:  # noqa: BLE001 - network, quota, service changes
        raise SpeechFailed(
            "Read-aloud could not be produced right now "
            f"({type(exc).__name__}). The text above is unchanged."
        ) from exc

    data = buffer.getvalue()
    if not data:
        raise SpeechFailed("Read-aloud returned no audio.")
    return SpeechResult(audio=data, language_code=gtts_code or "")
