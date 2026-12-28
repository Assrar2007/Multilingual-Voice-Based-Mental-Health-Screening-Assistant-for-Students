import os

import pytest

from mindcare import audio

WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 2048
MP3 = b"ID3\x03\x00\x00\x00" + b"\x00" * 2048


def test_rejects_empty_clip():
    assert not audio.validate(b"", "a.wav").ok
    assert not audio.validate(None, "a.wav").ok


def test_rejects_oversized_clip():
    check = audio.validate(b"\x00" * (audio.MAX_BYTES + 1), "a.wav")
    assert not check.ok
    assert "limit" in check.message


def test_rejects_disallowed_extension():
    check = audio.validate(WAV, "evil.exe")
    assert not check.ok


def test_rejects_non_audio_bytes_with_unknown_name():
    check = audio.validate(b"<html>" + b"x" * 2048, "")
    assert not check.ok


def test_accepts_wav_and_mp3():
    assert audio.validate(WAV, "note.wav").ok
    assert audio.validate(MP3, "note.mp3").ok


def test_sniff_beats_mislabelled_extension():
    check = audio.validate(WAV, "note.mp3")
    assert check.ok
    assert check.extension == "wav"


def test_temporary_audio_deletes_on_success():
    with audio.temporary_audio(WAV, "wav") as path:
        assert os.path.exists(path)
        saved = path
    assert not os.path.exists(saved)


def test_temporary_audio_deletes_on_exception():
    saved = None
    with pytest.raises(ValueError):
        with audio.temporary_audio(WAV, "wav") as path:
            saved = path
            raise ValueError("boom")
    assert saved and not os.path.exists(saved)


def test_temporary_audio_deletes_on_generator_close():
    gen = audio.temporary_audio(WAV, "wav")
    path = gen.__enter__()
    assert os.path.exists(path)
    gen.__exit__(GeneratorExit, GeneratorExit(), None)
    assert not os.path.exists(path)


def test_purge_is_safe_on_missing_file():
    assert audio.purge("definitely-not-a-file-12345") is False
    assert audio.purge("") is False
