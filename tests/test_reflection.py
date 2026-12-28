from mindcare import reflection


def test_no_scoring_or_labelling_api_exists():
    names = dir(reflection)
    for banned in ("classify_stress", "stress_level", "risk_score", "diagnose"):
        assert banned not in names


def test_matches_only_words_the_user_wrote():
    assert [t.key for t in reflection.matched_topics("I can't sleep before exams")] == [
        "study",
        "sleep",
    ]
    assert reflection.matched_topics("") == []


def test_summary_disclaims_itself():
    summary = reflection.topics_summary("exam stress is a lot")
    assert summary and "not a reading of how you are" in summary


def test_summary_is_none_when_nothing_matched():
    assert reflection.topics_summary("the weather is fine") is None


def test_prompts_always_available_even_with_no_match():
    prompts = reflection.reflection_prompts("the weather is fine")
    assert len(prompts) == 3
    assert all(p.endswith("?") for p in prompts)


def test_suggestions_are_deduplicated_and_capped():
    text = "exam stress and I can't sleep and I feel alone"
    out = reflection.suggestions_for(text, limit=4)
    assert len(out) == 4
    assert len({s.title for s in out}) == 4


def test_every_suggestion_states_its_basis():
    for topic in reflection.TOPICS:
        for s in topic.suggestions:
            assert s.basis.strip()
    for s in reflection.GENERAL_SUGGESTIONS:
        assert s.basis.strip()


def test_no_suggestion_makes_a_clinical_claim():
    banned = ("cure", "treat", "diagnos", "proven to", "clinically")
    for topic in reflection.TOPICS:
        for s in topic.suggestions:
            blob = (s.title + s.body + s.basis).lower()
            assert not any(b in blob for b in banned), s.title
