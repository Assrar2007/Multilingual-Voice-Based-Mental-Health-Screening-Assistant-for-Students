from mindcare import resources


def test_unknown_region_falls_back_to_directories_not_guesses():
    region = resources.get_region(None)
    assert region.code == "OTHER"
    assert not region.checked
    assert region.emergency is None
    assert any("findahelpline" in r.url for r in region.resources)


def test_india_region_has_emergency_and_helpline():
    region = resources.get_region("IN")
    assert region.checked
    assert region.emergency.contact == "112"
    assert any("14416" in r.contact for r in region.resources)


def test_every_resource_names_a_source():
    for region in resources.REGIONS:
        entries = list(region.resources) + ([region.emergency] if region.emergency else [])
        for item in entries:
            assert item.source.strip()


def test_verification_note_is_honest_about_review():
    note = resources.VERIFICATION_NOTE
    assert resources.LAST_CHECKED in note
    assert "no clinician has reviewed this app" in note


def test_urgent_message_does_not_claim_to_know_the_user():
    message = resources.urgent_help_message()
    assert "cannot tell how serious" in message
    for banned in ("we detect", "we have detected", "your risk"):
        assert banned not in message.lower()


def test_unknown_region_note_disclaims_location_tracking():
    assert "do not try to find out" in resources.UNKNOWN_REGION_NOTE
