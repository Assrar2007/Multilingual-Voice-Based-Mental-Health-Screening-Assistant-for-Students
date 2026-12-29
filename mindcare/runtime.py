"""Whether this deployment can offer voice input, and why not when it can't.

Two very different deployments share this code base:

* **Local** — Whisper and ffmpeg are installed, audio is transcribed on the
  student's own machine, and voice input is genuinely private.
* **Hosted** (e.g. Streamlit Community Cloud) — the dependencies are left out
  on purpose. Not only would they exceed the host's memory limit, but any
  recording would be uploaded to and processed on someone else's server, which
  is exactly what the app's privacy text promises does not happen.

So voice is not "broken" in a hosted build: it is withheld, and the UI says so
plainly rather than showing a control that fails.
"""

from __future__ import annotations

import importlib.util
import os
from dataclasses import dataclass

#: Set to "0"/"off"/"false" to force voice off even where Whisper is present
#: (useful when hosting a build yourself). Set to "1"/"on"/"true" to force it
#: on. Unset means: offer voice only if the dependencies are actually there.
ENV_FLAG = "MINDCARE_VOICE"

_TRUE = {"1", "true", "on", "yes"}
_FALSE = {"0", "false", "off", "no"}


@dataclass(frozen=True)
class VoiceSupport:
    available: bool
    reason: str

    def __bool__(self) -> bool:  # pragma: no cover - convenience only
        return self.available


def _module_present(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def voice_support(env=None, probe=None) -> VoiceSupport:
    """Decide whether to offer voice input.

    ``env`` and ``probe`` are injected in tests.
    """
    env = os.environ if env is None else env
    probe = _module_present if probe is None else probe

    flag = str(env.get(ENV_FLAG, "")).strip().lower()
    if flag in _FALSE:
        return VoiceSupport(False, "disabled-by-operator")
    forced_on = flag in _TRUE

    missing = [name for name in ("whisper", "torch") if not probe(name)]
    if missing and not forced_on:
        return VoiceSupport(False, "dependencies-missing")
    if missing and forced_on:
        # Respect the operator, but the error will be honest at use time.
        return VoiceSupport(True, "forced-on-despite-missing")
    return VoiceSupport(True, "ok")


#: Shown in place of the Voice tab in a text-only build.
TEXT_ONLY_NOTICE = """
**Voice input is not available in this hosted version — on purpose.**

Transcribing speech here would mean uploading your recording to the server
running this app and processing it there. This app's whole point is that your
words stay with you, so the hosted version simply leaves the feature out rather
than quietly breaking that promise.

If you want to speak instead of typing, run the app on your own computer. There
the recording never leaves your machine:

```
git clone <this repository>
pip install -r requirements.txt -r requirements-voice.txt
streamlit run app.py
```

You will also need the `ffmpeg` program installed. Typing works exactly the
same in both versions.
"""

OPERATOR_DISABLED_NOTICE = """
**Voice input has been turned off by whoever runs this app.** Typing works
normally.
"""
