"""Reflection prompts and general wellbeing suggestions.

What this module does NOT do, by design:

* It does not score stress, mood, risk or anything else.
* It does not label the user ("Low/Medium/High Stress" is gone).
* It does not infer a mental state from words, voice, accent or phrasing.

What it does: notice which *topics the user themselves wrote about*, using
plain word matching, and offer general, widely-published self-care ideas on
those topics, framed as options the user can ignore.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence


@dataclass(frozen=True)
class Suggestion:
    title: str
    body: str
    #: Where the idea comes from, in plain words. Never a clinical claim.
    basis: str


@dataclass(frozen=True)
class Topic:
    key: str
    label: str
    #: Lowercase words/phrases the user may have written. Crude on purpose and
    #: described as crude in the UI.
    cues: Sequence[str]
    prompts: Sequence[str]
    suggestions: Sequence[Suggestion]


_SLEEP = Topic(
    key="sleep",
    label="sleep",
    cues=(
        "sleep", "sleeping", "insomnia", "awake", "tired", "exhausted",
        "neend", "sona", "so nahi", "thookam", "thoonga", "thoongala",
    ),
    prompts=(
        "What does a usual night look like for you at the moment?",
        "Is there anything that already helps, even a little?",
    ),
    suggestions=(
        Suggestion(
            "A steadier sleep window",
            "Going to bed and getting up at roughly the same times, including "
            "at weekends, is one of the most commonly recommended starting "
            "points for sleep difficulties.",
            "General public-health sleep advice; not tailored to you.",
        ),
        Suggestion(
            "Wind-down time",
            "Many people find a quiet 30 minutes before bed — no screens, dim "
            "light — makes falling asleep easier. It does not work for "
            "everyone.",
            "Common sleep-hygiene guidance.",
        ),
    ),
)

_STUDY = Topic(
    key="study",
    label="study and exams",
    cues=(
        "exam", "exams", "test", "study", "studying", "assignment", "marks",
        "grades", "result", "semester", "deadline", "backlog", "viva",
        "padikka", "padippu", "padhai", "pariksha", "thervu",
    ),
    prompts=(
        "Which part of the work feels heaviest right now?",
        "If one thing on your list got easier, which would you pick?",
    ),
    suggestions=(
        Suggestion(
            "Smaller blocks",
            "Breaking work into short timed blocks with real breaks (for "
            "example 25 minutes on, 5 off) helps some people start when a big "
            "task feels immovable. Adjust the lengths to suit you.",
            "A widely used study technique, not a remedy for anything.",
        ),
        Suggestion(
            "One next action",
            "Writing down only the single next physical step — open the file, "
            "read one page — can make a stuck task easier to begin.",
            "A common productivity idea.",
        ),
        Suggestion(
            "Ask the institution",
            "Most colleges have academic advisers, counsellors or extension "
            "processes. Asking what is available costs nothing and is not a "
            "mark against you.",
            "General guidance about student services.",
        ),
    ),
)

_ALONE = Topic(
    key="connection",
    label="feeling alone",
    cues=(
        "alone", "lonely", "loneliness", "nobody", "no one", "isolated",
        "homesick", "friends", "akela", "akelay", "thaniya", "thani",
    ),
    prompts=(
        "Is there one person you would not mind hearing from this week?",
        "What would make reaching out easier, or harder?",
    ),
    suggestions=(
        Suggestion(
            "One small contact",
            "A short message to one person you already know is usually easier "
            "than planning something bigger. There is no obligation to "
            "explain how you are doing.",
            "General suggestion about social contact.",
        ),
        Suggestion(
            "Shared activity",
            "Some people find it easier to be around others while doing "
            "something — a study room, a sport, a society — than to meet in "
            "order to talk.",
            "General suggestion; may not suit you.",
        ),
    ),
)

_PRESSURE = Topic(
    key="pressure",
    label="pressure and worry",
    cues=(
        "stress", "stressed", "pressure", "anxious", "anxiety", "worry",
        "worried", "panic", "tense", "overwhelmed", "burnout",
        "tanav", "pareshan", "bayam", "bayama", "kavalai",
    ),
    prompts=(
        "If you had to name what is pressing on you most, what would it be?",
        "Has anything shifted recently — better or worse?",
    ),
    suggestions=(
        Suggestion(
            "Slow breathing",
            "Breathing out for longer than you breathe in, for a few minutes, "
            "settles some people. Stop if it feels uncomfortable.",
            "A common self-regulation exercise.",
        ),
        Suggestion(
            "Move the worry out of your head",
            "Writing worries down, or saying them to someone, sometimes makes "
            "them easier to look at than keeping them in mind.",
            "General, widely suggested practice.",
        ),
        Suggestion(
            "Talking to a professional",
            "Counselling services exist for ordinary pressure, not only for "
            "emergencies. Seeing someone does not mean anything is wrong with "
            "you.",
            "General information about support services.",
        ),
    ),
)

TOPICS: tuple[Topic, ...] = (_STUDY, _SLEEP, _ALONE, _PRESSURE)

#: Offered when nothing matched, or when the user shares very little.
GENERAL_PROMPTS: tuple[str, ...] = (
    "What has today been like for you?",
    "Is there something you would like to be different this week?",
    "What is one thing, however small, that has helped recently?",
)

GENERAL_SUGGESTIONS: tuple[Suggestion, ...] = (
    Suggestion(
        "There is no right amount to share",
        "You can stop here. Nothing you have written is stored once you close "
        "or clear this page.",
        "How this app is built.",
    ),
    Suggestion(
        "Talking to someone is always an option",
        "Campus counselling, a GP or doctor, a helpline, or someone you "
        "trust — any of these is a reasonable first step, at any level of "
        "difficulty.",
        "General information about support services.",
    ),
)


def matched_topics(text: str) -> list[Topic]:
    """Return the topics whose cue words appear in ``text``.

    This is literal substring matching on words the user wrote. It is not a
    classifier, it carries no confidence, and it says nothing about the person.
    """
    lowered = (text or "").lower()
    if not lowered.strip():
        return []
    return [t for t in TOPICS if any(cue in lowered for cue in t.cues)]


def reflection_prompts(text: str, limit: int = 3) -> list[str]:
    topics = matched_topics(text)
    prompts: list[str] = []
    for topic in topics:
        for prompt in topic.prompts:
            if prompt not in prompts:
                prompts.append(prompt)
    for prompt in GENERAL_PROMPTS:
        if len(prompts) >= limit:
            break
        if prompt not in prompts:
            prompts.append(prompt)
    return prompts[:limit]


def suggestions_for(text: str, limit: int = 4) -> list[Suggestion]:
    topics = matched_topics(text)
    out: list[Suggestion] = []
    seen: set[str] = set()
    for topic in topics:
        for suggestion in topic.suggestions:
            if suggestion.title not in seen:
                seen.add(suggestion.title)
                out.append(suggestion)
    for suggestion in GENERAL_SUGGESTIONS:
        if suggestion.title not in seen:
            seen.add(suggestion.title)
            out.append(suggestion)
    return out[:limit]


def topics_summary(text: str) -> Optional[str]:
    """A sentence naming what the *user* mentioned, or None."""
    topics = matched_topics(text)
    if not topics:
        return None
    labels = [t.label for t in topics]
    if len(labels) == 1:
        listed = labels[0]
    else:
        listed = ", ".join(labels[:-1]) + " and " + labels[-1]
    return (
        f"You mentioned {listed}. That is just the words you used — it is not "
        "a reading of how you are."
    )
