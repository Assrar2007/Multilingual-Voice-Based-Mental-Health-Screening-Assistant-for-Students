"""Audio intake: validation and strictly-scoped temporary files.

Recordings are treated as sensitive personal data:

* nothing is written outside a private temporary file;
* the file is deleted on success, on failure and on cancellation;
* the file's contents are never logged.
"""

from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional

MAX_BYTES = 25 * 1024 * 1024  # 25 MB — a long voice note, not a podcast.
MIN_BYTES = 1024              # below this it cannot be real audio.

#: Extensions we accept, mapped to the magic-byte checks we can actually make.
ALLOWED_EXTENSIONS = ("wav", "mp3", "m4a", "ogg", "flac", "webm")


class AudioError(Exception):
    """Raised when an upload cannot be safely accepted."""


@dataclass(frozen=True)
class AudioCheck:
    ok: bool
    message: str = ""
    extension: str = ""


def _extension(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lstrip(".").lower()


def sniff_container(data: bytes) -> Optional[str]:
    """Best-effort container identification from the first bytes.

    Returns ``None`` when we cannot tell. We do *not* treat "cannot tell" as
    "unsafe" on its own, because several accepted formats have no stable magic
    at offset zero; we combine it with the declared extension instead.
    """
    if len(data) < 12:
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"fLaC":
        return "flac"
    if data[4:8] == b"ftyp":
        return "m4a"
    if data[:3] == b"ID3" or (data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "mp3"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


def validate(data: bytes, filename: str = "") -> AudioCheck:
    """Validate an uploaded or recorded clip before it touches any model."""
    if data is None:
        return AudioCheck(False, "No audio was received.")
    size = len(data)
    if size < MIN_BYTES:
        return AudioCheck(
            False,
            "That clip is empty or far too short to contain speech. "
            "Try recording again.",
        )
    if size > MAX_BYTES:
        return AudioCheck(
            False,
            f"That file is {size / 1_048_576:.1f} MB. The limit is "
            f"{MAX_BYTES // 1_048_576} MB — please share a shorter clip.",
        )

    declared = _extension(filename)
    sniffed = sniff_container(data)

    if declared and declared not in ALLOWED_EXTENSIONS:
        return AudioCheck(
            False,
            f"'.{declared}' files are not accepted. Supported: "
            + ", ".join(ALLOWED_EXTENSIONS)
            + ".",
        )

    if sniffed is None and not declared:
        return AudioCheck(
            False,
            "We could not recognise this as an audio file. Supported: "
            + ", ".join(ALLOWED_EXTENSIONS)
            + ".",
        )

    if sniffed is not None and sniffed not in ALLOWED_EXTENSIONS:
        return AudioCheck(
            False,
            "This file does not look like audio we can read.",
        )

    if sniffed and declared and sniffed != declared:
        # Not necessarily an attack — browsers mislabel. Accept the sniffed
        # type, which is what the decoder will actually see.
        return AudioCheck(True, "", sniffed)

    return AudioCheck(True, "", sniffed or declared)


@contextmanager
def temporary_audio(data: bytes, extension: str = "wav") -> Iterator[str]:
    """Write ``data`` to a private temp file and guarantee its deletion.

    The file is removed when the block exits, including on exception and on
    ``GeneratorExit`` (for example a Streamlit rerun cancelling the work).
    """
    suffix = "." + (extension or "wav").lstrip(".")
    handle = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    path = handle.name
    try:
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        finally:
            handle.close()
        yield path
    finally:
        purge(path)


def purge(path: str) -> bool:
    """Delete ``path`` if it exists. Returns True when a file was removed."""
    if not path:
        return False
    try:
        os.remove(path)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        # Best effort: on Windows a handle may still be open. Mark it for the
        # OS to clean rather than leaving a readable file behind silently.
        try:
            with open(path, "wb") as fh:  # overwrite contents
                fh.truncate(0)
        except OSError:
            pass
        return False
