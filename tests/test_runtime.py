from mindcare import runtime


def probe(*present):
    return lambda name: name in present


BOTH = probe("whisper", "torch")
NEITHER = probe()


def test_voice_offered_when_dependencies_present():
    s = runtime.voice_support(env={}, probe=BOTH)
    assert s.available and s.reason == "ok"


def test_voice_withheld_when_dependencies_missing():
    s = runtime.voice_support(env={}, probe=NEITHER)
    assert not s.available
    assert s.reason == "dependencies-missing"


def test_partial_dependencies_still_withhold():
    s = runtime.voice_support(env={}, probe=probe("torch"))
    assert not s.available


def test_operator_can_force_voice_off():
    for value in ("0", "false", "OFF", "no"):
        s = runtime.voice_support(env={runtime.ENV_FLAG: value}, probe=BOTH)
        assert not s.available
        assert s.reason == "disabled-by-operator"


def test_operator_can_force_voice_on():
    s = runtime.voice_support(env={runtime.ENV_FLAG: "1"}, probe=NEITHER)
    assert s.available
    assert s.reason == "forced-on-despite-missing"


def test_off_beats_on_when_dependencies_exist():
    s = runtime.voice_support(env={runtime.ENV_FLAG: "0"}, probe=BOTH)
    assert not s.available


def test_unrecognised_flag_falls_back_to_detection():
    s = runtime.voice_support(env={runtime.ENV_FLAG: "maybe"}, probe=NEITHER)
    assert not s.available and s.reason == "dependencies-missing"


def test_text_only_notice_explains_privacy_not_breakage():
    text = runtime.TEXT_ONLY_NOTICE.lower()
    assert "on purpose" in text
    assert "uploading your recording" in text
    assert "run the app on your own computer" in text


def test_text_only_privacy_copy_does_not_claim_local_transcription():
    from mindcare import ui_text

    text = ui_text.PRIVACY_SUMMARY_TEXT_ONLY.lower()
    assert "whisper" not in text
    assert "no voice input" in text
    # The voice-enabled copy is the one that may mention Whisper.
    assert "whisper" in ui_text.PRIVACY_SUMMARY.lower()
