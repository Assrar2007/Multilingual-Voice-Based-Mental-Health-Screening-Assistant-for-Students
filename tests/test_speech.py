import pytest

from mindcare import speech


class FakeTTS:
    def __init__(self, text, lang, timeout=None, payload=b"audio", error=None):
        self.text, self.lang = text, lang
        self.payload, self.error = payload, error

    def write_to_fp(self, fp):
        if self.error:
            raise self.error
        fp.write(self.payload)


def factory(**overrides):
    def make(text, lang, timeout=None):
        return FakeTTS(text, lang, timeout, **overrides)

    return make


def test_external_notice_names_the_recipient():
    assert "Google" in speech.EXTERNAL_NOTICE
    assert "over the internet" in speech.EXTERNAL_NOTICE


def test_hinglish_read_aloud_is_refused_with_a_reason():
    assert not speech.can_speak("hi-en")
    reason = speech.unsupported_reason("hi-en")
    assert "no voice that reads it accurately" in reason
    with pytest.raises(speech.SpeechUnavailable):
        speech.synthesize("kuch bhi likha hai", "hi-en", factory=factory())


def test_unknown_language_is_refused():
    assert not speech.can_speak("fr")
    with pytest.raises(speech.SpeechUnavailable):
        speech.synthesize("bonjour", "fr", factory=factory())


def test_empty_text_is_refused():
    with pytest.raises(speech.SpeechUnavailable):
        speech.synthesize("   ", "en", factory=factory())


def test_overlong_text_is_refused():
    with pytest.raises(speech.SpeechUnavailable):
        speech.synthesize("x" * (speech.MAX_SPEECH_CHARS + 1), "en", factory=factory())


def test_successful_synthesis_returns_bytes_and_writes_no_file(tmp_path):
    result = speech.synthesize("I could not sleep", "en", factory=factory())
    assert result.audio == b"audio"
    assert result.language_code == "en"
    assert list(tmp_path.iterdir()) == []


def test_service_failure_is_reported_not_swallowed():
    with pytest.raises(speech.SpeechFailed) as exc:
        speech.synthesize("hello there", "en",
                          factory=factory(error=ConnectionError("down")))
    assert "unchanged" in str(exc.value)


def test_tamil_maps_to_its_own_voice():
    result = speech.synthesize("வணக்கம் நண்பரே", "ta", factory=factory())
    assert result.language_code == "ta"
