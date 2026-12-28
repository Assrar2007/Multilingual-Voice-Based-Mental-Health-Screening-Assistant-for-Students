"""Explicit, testable language handling.

Design rules enforced here:

* The **user** chooses the language. Automatic detection is only ever a
  *suggestion* the user can accept or reject.
* An unrecognised language is never silently relabelled as English. It is
  reported as ``None`` (unknown) and the UI must ask.
* Detection confidence is surfaced, not hidden.
* Nothing about language, accent or code-switching is treated as information
  about the person's wellbeing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence


@dataclass(frozen=True)
class Language:
    code: str                  # internal code used across the app
    english_name: str
    native_name: str
    whisper_code: Optional[str]  # language hint passed to Whisper, or None
    gtts_code: Optional[str]     # gTTS language code, or None if unsupported
    # Honest description of what we can and cannot do for this language.
    caveat: str
    # langid codes that map onto this app language.
    detector_codes: Sequence[str] = field(default_factory=tuple)


SUPPORTED: tuple[Language, ...] = (
    Language(
        code="en",
        english_name="English",
        native_name="English",
        whisper_code="en",
        gtts_code="en",
        caveat=(
            "Speech recognition is strongest here, but it still mishears names, "
            "slang and words from other languages."
        ),
        detector_codes=("en",),
    ),
    Language(
        code="hi",
        english_name="Hindi",
        native_name="हिन्दी",
        whisper_code="hi",
        gtts_code="hi",
        caveat=(
            "Transcription and read-aloud work best with Devanagari Hindi. "
            "Quality drops for heavily mixed speech."
        ),
        detector_codes=("hi",),
    ),
    Language(
        code="hi-en",
        english_name="Hindi and English mixed",
        native_name="Hinglish",
        whisper_code="hi",
        # gTTS has no Hinglish voice. Reading Roman-script Hinglish with an
        # English or Hindi voice is unreliable, so we do not offer read-aloud.
        gtts_code=None,
        caveat=(
            "There is no speech model trained for Hinglish here. Transcription "
            "uses the Hindi model and often mis-renders Roman-script words. "
            "Read-aloud is turned off for Hinglish because no accurate voice is "
            "available."
        ),
        detector_codes=(),
    ),
    Language(
        code="ta",
        english_name="Tamil",
        native_name="தமிழ்",
        whisper_code="ta",
        gtts_code="ta",
        caveat=(
            "Tamil transcription is noticeably less accurate than English, "
            "especially with background noise or mixed English words."
        ),
        detector_codes=("ta",),
    ),
)

BY_CODE = {lang.code: lang for lang in SUPPORTED}

#: Returned by :func:`detect_language` when the text is not confidently one of
#: the supported languages.
UNKNOWN = None

# langid returns a normalised log-probability. Below this we refuse to guess.
# Chosen conservatively: we would rather ask the user than mislabel them.
CONFIDENCE_FLOOR = 0.85

# Below this many characters, detection is noise.
MIN_DETECTION_CHARS = 12


@dataclass(frozen=True)
class DetectionResult:
    """Outcome of an automatic language *suggestion*."""

    language: Optional[Language]
    confidence: float
    reason: str

    @property
    def is_confident(self) -> bool:
        return self.language is not None and self.confidence >= CONFIDENCE_FLOOR


def get(code: str) -> Language:
    """Look up a supported language, raising ``KeyError`` for anything else."""
    return BY_CODE[code]


def is_supported(code: Optional[str]) -> bool:
    return code in BY_CODE


def choices() -> list[tuple[str, str]]:
    """``(code, label)`` pairs for a selection widget, in display order."""
    return [
        (lang.code, f"{lang.native_name} — {lang.english_name}")
        for lang in SUPPORTED
    ]


def looks_code_switched(text: str) -> bool:
    """True when the text mixes Latin script with an Indic script.

    This is a *script* observation only. It says nothing about the speaker.
    """
    has_latin = any("a" <= ch.lower() <= "z" for ch in text)
    has_indic = any(
        "\u0900" <= ch <= "\u097F" or "\u0B80" <= ch <= "\u0BFF" for ch in text
    )
    return has_latin and has_indic


def detect_language(text: str, classifier=None) -> DetectionResult:
    """Suggest a language for ``text``.

    Never returns a fallback guess: if we are not confident, ``language`` is
    ``None`` and the caller must ask the user.

    ``classifier`` is injected for testing; by default ``langid`` is used and a
    missing ``langid`` install degrades to "unknown" rather than crashing.
    """
    stripped = (text or "").strip()
    if len(stripped) < MIN_DETECTION_CHARS:
        return DetectionResult(None, 0.0, "too-short")

    if classifier is None:
        classifier = _default_classifier()
        if classifier is None:
            return DetectionResult(None, 0.0, "detector-unavailable")

    try:
        code, score = classifier(stripped)
    except Exception:  # noqa: BLE001 - detection must never break the app
        return DetectionResult(None, 0.0, "detector-error")

    confidence = _normalise(score)

    if looks_code_switched(stripped):
        return DetectionResult(None, confidence, "mixed-script")

    language = None
    for lang in SUPPORTED:
        if code in lang.detector_codes:
            language = lang
            break

    if language is None:
        # Deliberately NOT defaulting to English.
        return DetectionResult(None, confidence, f"unsupported:{code}")

    if confidence < CONFIDENCE_FLOOR:
        return DetectionResult(None, confidence, "low-confidence")

    return DetectionResult(language, confidence, "ok")


_IDENTIFIER = None
_IDENTIFIER_TRIED = False


def _default_classifier():
    """A langid classifier that returns real probabilities, built once.

    ``langid.classify`` returns an unnormalised log-probability: a plainly
    English sentence scores about -105, which carries no usable scale. Asking
    langid to normalise gives a genuine 0..1 probability, which is what
    CONFIDENCE_FLOOR is expressed in. Built lazily and cached, because loading
    the model takes a moment.
    """
    global _IDENTIFIER, _IDENTIFIER_TRIED
    if _IDENTIFIER_TRIED:
        return _IDENTIFIER
    _IDENTIFIER_TRIED = True
    try:
        from langid.langid import LanguageIdentifier, model

        identifier = LanguageIdentifier.from_modelstring(model, norm_probs=True)
        _IDENTIFIER = identifier.classify
    except Exception:  # noqa: BLE001 - ImportError or a model-format change
        _IDENTIFIER = None
    return _IDENTIFIER


def _normalise(score: float) -> float:
    """Map a langid-style score into ``0..1``.

    The app's own classifier is normalised, so it yields ``0..1`` directly.
    An injected or older classifier may return a negative log-probability; the
    mapping below is a crude fallback for that case and is not a calibrated
    confidence.
    """
    try:
        value = float(score)
    except (TypeError, ValueError):
        return 0.0
    if 0.0 <= value <= 1.0:
        return value
    if value < 0:
        # Log-probabilities: anything above -50 is "fairly sure" in practice.
        # This is a rough mapping and is treated as such.
        return max(0.0, min(1.0, 1.0 + value / 200.0))
    return 0.0


def describe_detection(result: DetectionResult) -> str:
    """A plain-language, non-alarming explanation for the UI."""
    messages = {
        "too-short": "That is too short for us to guess the language — please pick one.",
        "detector-unavailable": "Automatic language detection is not installed, so please pick a language.",
        "detector-error": "Automatic language detection failed, so please pick a language.",
        "mixed-script": "This looks like it mixes scripts. Automatic detection is unreliable for mixed text — please confirm the language.",
        "low-confidence": "We are not confident enough to guess the language — please pick one.",
        "ok": "",
    }
    if result.reason.startswith("unsupported:"):
        return (
            "This does not look like English, Hindi, Hinglish or Tamil. "
            "Those are the only languages this app supports — you can still "
            "type in any language, but the suggestions and read-aloud will not "
            "be adapted to it."
        )
    return messages.get(result.reason, "Please pick a language.")


def supported_codes() -> Iterable[str]:
    return BY_CODE.keys()
