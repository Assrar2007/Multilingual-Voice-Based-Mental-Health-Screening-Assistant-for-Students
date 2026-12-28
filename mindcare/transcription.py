"""Speech-to-text via OpenAI Whisper, running locally on the app host.

Nothing in this module sends audio to a third-party service. The model runs
wherever the Streamlit process runs — which is the app *host*, not necessarily
the student's own computer. The UI must say so.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

DEFAULT_MODEL = "tiny"
AVAILABLE_MODELS = ("tiny", "base", "small")


class TranscriptionUnavailable(Exception):
    """Whisper (or its runtime, e.g. ffmpeg) is not usable here."""


class TranscriptionFailed(Exception):
    """The model loaded but could not transcribe this clip."""


@dataclass(frozen=True)
class Transcript:
    text: str
    language_code: Optional[str]
    #: Whisper's own language guess, when it offers one. Treated as a hint.
    model_name: str

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()


def load_model(name: str = DEFAULT_MODEL, loader=None):
    """Load a Whisper model.

    Callers are expected to memoise this (Streamlit's ``@st.cache_resource``)
    so it is not reloaded on every rerun.
    """
    if name not in AVAILABLE_MODELS:
        raise ValueError(f"Unknown model {name!r}; choose from {AVAILABLE_MODELS}.")
    if loader is None:
        try:
            import whisper
        except ImportError as exc:  # pragma: no cover - env dependent
            raise TranscriptionUnavailable(
                "Whisper is not installed. Run 'pip install -r requirements.txt'. "
                "You can still use this app by typing instead of recording."
            ) from exc
        loader = whisper.load_model
    try:
        return loader(name)
    except Exception as exc:  # noqa: BLE001
        raise TranscriptionUnavailable(
            "The speech model could not be loaded on this machine "
            f"({type(exc).__name__}). You can still type your message instead."
        ) from exc


def transcribe(model, path: str, language_hint: Optional[str] = None,
               model_name: str = DEFAULT_MODEL) -> Transcript:
    """Transcribe the audio at ``path``.

    ``language_hint`` is the *user's* chosen language, passed to Whisper so it
    does not have to guess. It is a hint, not a constraint on the user.
    """
    kwargs = {"fp16": False}
    if language_hint:
        kwargs["language"] = language_hint
    try:
        result = model.transcribe(path, **kwargs)
    except FileNotFoundError as exc:
        raise TranscriptionUnavailable(
            "ffmpeg was not found, so audio cannot be decoded. Install ffmpeg "
            "and restart the app, or type your message instead."
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise TranscriptionFailed(
            "We could not turn that recording into text "
            f"({type(exc).__name__}). You can try again or type instead."
        ) from exc

    if not isinstance(result, dict):
        raise TranscriptionFailed("The speech model returned an unexpected result.")

    text = (result.get("text") or "").strip()
    detected = result.get("language")
    return Transcript(
        text=text,
        language_code=detected if isinstance(detected, str) else None,
        model_name=model_name,
    )
