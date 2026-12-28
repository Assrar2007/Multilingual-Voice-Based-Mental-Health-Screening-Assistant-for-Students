import pytest

from mindcare import languages


def fake(code, score):
    return lambda text: (code, score)


def test_unknown_language_is_not_relabelled_english():
    result = languages.detect_language("ceci est un texte assez long en francais",
                                       classifier=fake("fr", 0.99))
    assert result.language is None
    assert result.reason == "unsupported:fr"
    assert "only languages this app supports" in languages.describe_detection(result)


def test_low_confidence_refuses_to_guess():
    result = languages.detect_language("some reasonably long sentence here",
                                       classifier=fake("en", 0.2))
    assert result.language is None
    assert result.reason == "low-confidence"
    assert not result.is_confident


def test_confident_supported_language():
    result = languages.detect_language("I have not been sleeping well this week",
                                       classifier=fake("en", 0.97))
    assert result.language is languages.get("en")
    assert result.is_confident


def test_short_text_is_not_detected():
    result = languages.detect_language("hi", classifier=fake("en", 1.0))
    assert result.reason == "too-short"
    assert result.language is None


def test_detector_error_degrades_gracefully():
    def boom(text):
        raise RuntimeError("detector exploded")

    result = languages.detect_language("a long enough sentence to try", classifier=boom)
    assert result.language is None
    assert result.reason == "detector-error"


def test_mixed_script_is_flagged_not_guessed():
    result = languages.detect_language("exam ke baare mein सोच रहा हूँ bahut",
                                       classifier=fake("hi", 0.99))
    assert result.language is None
    assert result.reason == "mixed-script"


def test_log_probability_scores_are_normalised():
    assert languages._normalise(-10.0) == pytest.approx(0.95)
    assert languages._normalise(-1000.0) == 0.0
    assert languages._normalise(0.5) == 0.5
    assert languages._normalise("nonsense") == 0.0


def test_hinglish_has_no_tts_voice():
    assert languages.get("hi-en").gtts_code is None


def test_every_supported_language_has_a_caveat():
    for lang in languages.SUPPORTED:
        assert lang.caveat.strip()


def test_choices_cover_all_supported():
    assert {c for c, _ in languages.choices()} == set(languages.supported_codes())


def test_default_classifier_returns_real_probabilities():
    """Regression: langid's raw log-probabilities broke the confidence floor.

    `langid.classify` scores a plainly English sentence at about -105, which
    our fallback mapping turned into 0.47 — below CONFIDENCE_FLOOR — so no
    suggestion ever appeared. The normalised identifier must score it near 1.
    """
    classify = languages._default_classifier()
    if classify is None:
        pytest.skip("langid is not installed")
    code, score = classify("I have exams next week and I have not been sleeping well.")
    assert code == "en"
    assert 0.0 <= score <= 1.0
    assert score >= languages.CONFIDENCE_FLOOR


def test_detection_suggests_english_for_plain_english():
    if languages._default_classifier() is None:
        pytest.skip("langid is not installed")
    result = languages.detect_language(
        "I have exams next week and I have not been sleeping well."
    )
    assert result.is_confident
    assert result.language is languages.get("en")


def test_detection_suggests_tamil_for_tamil():
    if languages._default_classifier() is None:
        pytest.skip("langid is not installed")
    result = languages.detect_language("எனக்கு அடுத்த வாரம் தேர்வு இருக்கிறது")
    assert result.is_confident
    assert result.language is languages.get("ta")
