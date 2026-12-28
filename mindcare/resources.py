"""Support and emergency resources, with explicit provenance.

Rules this module exists to enforce:

* Every entry records *when* and *how* it was checked, and that is shown to the
  user. We do not claim resources are "verified" beyond what was actually done.
* Where we have not checked a region, we say so and point to a maintained
  directory instead of inventing numbers.
* No resource list is presented as a crisis assessment or triage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

#: Date on which the entries below were last checked by a person/assistant
#: against the sources named in each entry. Update this when you re-check.
LAST_CHECKED = "2026-12-28"

VERIFICATION_NOTE = (
    "These entries were last checked on "
    f"{LAST_CHECKED} against the sources named beside each one. Numbers and "
    "opening hours change. Nobody from this project operates these services, "
    "and no clinician has reviewed this app."
)


@dataclass(frozen=True)
class Resource:
    name: str
    contact: str
    description: str
    #: Where the detail came from, named so a reader can re-check it.
    source: str
    url: Optional[str] = None
    hours: str = ""


@dataclass(frozen=True)
class Region:
    code: str
    label: str
    emergency: Optional[Resource]
    resources: Sequence[Resource]
    #: True when we hold checked, region-specific entries.
    checked: bool


_INDIA = Region(
    code="IN",
    label="India",
    emergency=Resource(
        name="Emergency services",
        contact="112",
        description=(
            "India's single national emergency number, for police, fire and "
            "ambulance."
        ),
        source="Government of India Emergency Response Support System (ERSS), 112.gov.in",
        url="https://112.gov.in/",
        hours="24/7",
    ),
    resources=(
        Resource(
            name="Tele-MANAS",
            contact="14416 (also 1800-891-4416)",
            description=(
                "India's free national tele-mental-health helpline, run by the "
                "Ministry of Health and Family Welfare with NIMHANS as nodal "
                "centre. Callers can choose a language."
            ),
            source=(
                "Ministry of Health and Family Welfare / NIMHANS public "
                "information on the National Tele Mental Health Programme"
            ),
            url="https://telemanas.mohfw.gov.in/",
            hours="24/7",
        ),
    ),
    checked=True,
)

_ELSEWHERE = Region(
    code="OTHER",
    label="Somewhere else, or I would rather not say",
    emergency=None,
    resources=(
        Resource(
            name="Find A Helpline",
            contact="findahelpline.com",
            description=(
                "A directory of crisis and mental-health helplines covering "
                "many countries, run by ThroughLine. Choose your country to "
                "see what is available there."
            ),
            source="findahelpline.com (operated by ThroughLine Limited)",
            url="https://findahelpline.com/",
        ),
        Resource(
            name="IASP crisis centre directory",
            contact="iasp.info/crisis-centres",
            description=(
                "The International Association for Suicide Prevention's list "
                "of crisis centres by country."
            ),
            source="iasp.info",
            url="https://www.iasp.info/crisis-centres/",
        ),
    ),
    checked=False,
)

REGIONS: tuple[Region, ...] = (_INDIA, _ELSEWHERE)
BY_CODE = {r.code: r for r in REGIONS}

DEFAULT_REGION = "OTHER"

UNKNOWN_REGION_NOTE = (
    "We do not know where you are and we do not try to find out. Pick a "
    "region if you want local numbers; otherwise the directories below cover "
    "most countries."
)


def get_region(code: Optional[str]) -> Region:
    """Return a region, falling back to the directory-only entry.

    We never guess a region from language, IP address or anything else.
    """
    return BY_CODE.get(code or "", BY_CODE[DEFAULT_REGION])


def region_choices() -> list[tuple[str, str]]:
    return [(r.code, r.label) for r in REGIONS]


def urgent_help_message() -> str:
    """Wording shown when the user asks for urgent help.

    Written to avoid claiming to know the person's situation.
    """
    return (
        "We cannot tell how serious things are for you — only you know that, "
        "and this app has no way of judging it. If you might be in danger, or "
        "you are thinking about ending your life, please contact emergency "
        "services or a crisis line now, or tell someone near you. You do not "
        "have to be certain it is an emergency to call."
    )


def trusted_person_prompt() -> str:
    return (
        "Is there one person — a friend, a relative, a warden, a tutor — you "
        "could tell that you are having a hard time? You do not have to "
        "explain everything to them."
    )
