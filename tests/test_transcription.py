import pytest

from mindcare import transcription as tr


class Model:
    def __init__(self, result=None, error=None):
        self.result, self.error = result, error
        self.kwargs = None

    def transcribe(self, path, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.result


def test_rejects_unknown_model_name():
    with pytest.raises(ValueError):
        tr.load_model("enormous")


def test_loader_failure_becomes_actionable_message():
    def loader(name):
        raise OSError("no disk")

    with pytest.raises(tr.TranscriptionUnavailable) as exc:
        tr.load_model("tiny", loader=loader)
    assert "type your message" in str(exc.value)


def test_language_hint_is_passed_through():
    model = Model({"text": " hello ", "language": "en"})
    result = tr.transcribe(model, "x.wav", language_hint="ta")
    assert model.kwargs["language"] == "ta"
    assert result.text == "hello"
    assert result.language_code == "en"


def test_missing_ffmpeg_is_reported_clearly():
    model = Model(error=FileNotFoundError("ffmpeg"))
    with pytest.raises(tr.TranscriptionUnavailable) as exc:
        tr.transcribe(model, "x.wav")
    assert "ffmpeg" in str(exc.value)


def test_model_error_becomes_transcription_failed():
    model = Model(error=RuntimeError("tensor"))
    with pytest.raises(tr.TranscriptionFailed):
        tr.transcribe(model, "x.wav")


def test_unexpected_result_shape_is_rejected():
    with pytest.raises(tr.TranscriptionFailed):
        tr.transcribe(Model("just a string"), "x.wav")


def test_empty_transcript_is_flagged_not_hidden():
    result = tr.transcribe(Model({"text": "   ", "language": "en"}), "x.wav")
    assert result.is_empty
