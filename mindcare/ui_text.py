"""User-facing copy, kept out of the UI code so it can be reviewed as writing."""

APP_NAME = "MindCare"
TAGLINE = "A quiet place to put your thoughts into words."

WHAT_THIS_IS = """
**What this is.** A space to put into words how your week is going, and to
see some general ideas and support options in response.

**What this is not.** It is not a test, a screening tool, a diagnosis or a
crisis service. It cannot tell how you are feeling, and it does not try to.
Nothing here is a substitute for a counsellor, a doctor or a person who knows
you.
"""

PRIVACY_SUMMARY = """
- Your words and recordings stay on the machine running this app. They are kept
  only while the page is open and are **not saved to any database**.
- Speech-to-text runs **locally on that machine** using Whisper. Audio is
  written to a temporary file only for as long as the model needs it, then
  deleted — on success, on failure and if you cancel.
- Nothing is sent to an outside service unless you press a button that says it
  will. Read-aloud is the only such feature, and it asks first.
- There is no account, no profile, no history, no score and no tracking of you
  over time.
"""

PRIVACY_SUMMARY_TEXT_ONLY = """
- Your words stay on the machine running this app. They are kept only while the
  page is open and are **not saved to any database**.
- This version has **no voice input**, so no recording is ever made, uploaded
  or transcribed.
- Nothing is sent to an outside service unless you press a button that says it
  will. Read-aloud is the only such feature, and it asks first.
- There is no account, no profile, no history, no score and no tracking of you
  over time.
"""

HOSTING_CAVEAT = """
If someone else is hosting this app for you (for example on Streamlit Community
Cloud), "stays on the machine running this app" means *their* server, not your
phone or laptop. Ask whoever runs it where that is before sharing anything you
would not want on their machine.
"""

TRANSCRIPT_CAVEAT = """
Speech recognition gets things wrong — especially names, slang, accents, noisy
rooms and sentences that mix languages. **Read what it produced and fix it**
before going on. It is your words that matter, not the model's version of them.
"""

NOT_A_READING = (
    "Nothing below is a judgement about you. This app has no way of knowing "
    "how you are, and anything it shows is a general suggestion you are free "
    "to ignore."
)

URGENT_BUTTON = "I need help now"
URGENT_HEADING = "Getting help right now"

NO_PRESSURE = (
    "Share as much or as little as you want. You can stop at any point, and "
    "you can clear everything with one button."
)
