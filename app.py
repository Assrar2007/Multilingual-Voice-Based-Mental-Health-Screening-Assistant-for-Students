"""MindCare — a non-diagnostic, multilingual student wellbeing companion.

Run with:  streamlit run app.py

Deliberate design decisions, so a reader can check them:

* No stress score, no risk level, no classification of the user.
* The user picks their language; automatic detection only ever suggests.
* Audio is transcribed locally and the temporary file is always deleted.
* The only outbound network call is read-aloud, and it is opt-in per use.
"""

from __future__ import annotations

import streamlit as st

from mindcare import audio as audio_mod
from mindcare import languages, reflection, resources, runtime, speech, transcription
from mindcare import ui_text as copy

st.set_page_config(
    page_title=f"{copy.APP_NAME} — student wellbeing",
    page_icon="🌱",
    layout="centered",
)

# --------------------------------------------------------------------------
# Styling: readable type, AA-contrast colours, visible focus, reduced motion.
# --------------------------------------------------------------------------
st.markdown(
    """
    <style>
      :root {
        --mc-ink: #16202a;
        --mc-muted: #44525f;
        --mc-line: #d3dbe2;
        --mc-accent: #1f5c4b;      /* 7.0:1 on white */
        --mc-urgent: #8a1c1c;      /* 8.3:1 on white */
        --mc-soft: #f3f7f5;
      }
      html, body, [class*="st-"] { font-size: 1.02rem; line-height: 1.65; }
      .main .block-container { max-width: 46rem; padding-top: 2.2rem; }
      h1, h2, h3 { color: var(--mc-ink); letter-spacing: -0.01em; }
      .mc-lede { color: var(--mc-muted); font-size: 1.08rem; }
      .mc-card {
        border: 1px solid var(--mc-line); border-radius: 12px;
        padding: 1rem 1.15rem; background: var(--mc-soft); margin: 0.6rem 0;
      }
      .mc-card h4 { margin: 0 0 .35rem 0; color: var(--mc-accent); font-size: 1.02rem; }
      .mc-basis { color: var(--mc-muted); font-size: .86rem; font-style: italic; }
      .mc-urgent {
        border-left: 5px solid var(--mc-urgent); background: #fdf4f4;
        padding: 1rem 1.15rem; border-radius: 8px;
      }
      :focus-visible { outline: 3px solid var(--mc-accent) !important; outline-offset: 2px; }
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
          animation-duration: .001ms !important; transition-duration: .001ms !important;
        }
      }
      @media (prefers-color-scheme: dark) {
        :root { --mc-ink:#e8eef2; --mc-muted:#b3c0ca; --mc-line:#39454f;
                --mc-accent:#7fd4b8; --mc-urgent:#ff9b9b; --mc-soft:#1b242c; }
        .mc-urgent { background:#2a1c1c; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------
def _init_state() -> None:
    defaults = {
        "onboarded": False,
        "language": None,
        "region": resources.DEFAULT_REGION,
        "transcript": "",
        "transcript_source": "",   # "typed" | "audio"
        "detection": None,
        "speech_bytes": None,
        "model_size": transcription.DEFAULT_MODEL,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def clear_everything() -> None:
    """Forget the session's content. No copy is kept anywhere."""
    for key in ("transcript", "transcript_source", "detection", "speech_bytes"):
        st.session_state[key] = "" if key.startswith("transcript") else None


_init_state()


@st.cache_resource(show_spinner=False)
def _get_model(size: str):
    return transcription.load_model(size)


# --------------------------------------------------------------------------
# Always-available urgent help (never hidden behind a flow)
# --------------------------------------------------------------------------
def render_urgent_help(expanded: bool = False) -> None:
    region = resources.get_region(st.session_state["region"])
    with st.expander(f"🆘 {copy.URGENT_HEADING}", expanded=expanded):
        st.markdown(
            f'<div class="mc-urgent">{resources.urgent_help_message()}</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        st.selectbox(
            "Where are you? (used only to choose which numbers to show)",
            options=[code for code, _ in resources.region_choices()],
            format_func=lambda c: dict(resources.region_choices())[c],
            key="region",
        )
        region = resources.get_region(st.session_state["region"])

        if not region.checked:
            st.info(resources.UNKNOWN_REGION_NOTE)

        if region.emergency:
            st.markdown(
                f"**{region.emergency.name} — {region.emergency.contact}**  \n"
                f"{region.emergency.description}"
            )
        for item in region.resources:
            link = f" — [{item.url}]({item.url})" if item.url else ""
            hours = f" · {item.hours}" if item.hours else ""
            st.markdown(
                f"**{item.name} — {item.contact}**{hours}  \n"
                f"{item.description}{link}  \n"
                f"<span class='mc-basis'>Source: {item.source}</span>",
                unsafe_allow_html=True,
            )
        st.caption(resources.VERIFICATION_NOTE)
        st.markdown(f"_{resources.trusted_person_prompt()}_")


# --------------------------------------------------------------------------
# Step 1 — onboarding
# --------------------------------------------------------------------------
def render_onboarding() -> None:
    st.title(f"🌱 {copy.APP_NAME}")
    st.markdown(f"<p class='mc-lede'>{copy.TAGLINE}</p>", unsafe_allow_html=True)
    st.markdown(copy.WHAT_THIS_IS)
    voice = runtime.voice_support()
    st.subheader("What happens to what you write or say")
    if voice.available:
        st.markdown(copy.PRIVACY_SUMMARY)
        st.warning(copy.HOSTING_CAVEAT)
    else:
        st.markdown(copy.PRIVACY_SUMMARY_TEXT_ONLY)

    st.subheader("Languages")
    for lang in languages.SUPPORTED:
        caveat = lang.caveat if voice.available else _typing_caveat(lang)
        st.markdown(f"- **{lang.native_name} ({lang.english_name})** — {caveat}")
    st.caption(
        "You choose the language. The app never assumes it from where you are "
        "or who you are."
    )

    render_urgent_help()

    st.write("")
    if st.button("I've read this — continue", type="primary"):
        st.session_state["onboarded"] = True
        st.rerun()


def _typing_caveat(lang) -> str:
    """Language note for a text-only build, where transcription is irrelevant."""
    if lang.gtts_code is None:
        return (
            "You can type in it, but read-aloud is unavailable because there is "
            "no voice that reads it accurately."
        )
    return "You can type in it, and have the result read back to you."


# --------------------------------------------------------------------------
# Step 2 — language
# --------------------------------------------------------------------------
def render_language_picker() -> None:
    st.subheader("1. Choose a language")
    options = [code for code, _ in languages.choices()]
    labels = dict(languages.choices())
    current = st.session_state["language"]
    index = options.index(current) if current in options else 0
    chosen = st.radio(
        "Which language would you like to use?",
        options=options,
        index=index,
        format_func=lambda c: labels[c],
        horizontal=False,
    )
    st.session_state["language"] = chosen
    lang = languages.get(chosen)
    st.caption(lang.caveat if runtime.voice_support().available
               else _typing_caveat(lang))


# --------------------------------------------------------------------------
# Step 3 — input
# --------------------------------------------------------------------------
def render_input() -> None:
    st.subheader("2. Say or write what's on your mind")
    st.caption(copy.NO_PRESSURE)

    voice = runtime.voice_support()
    tab_labels = ["✍️ Type"] + (["🎙️ Voice"] if voice.available else ["🎙️ Voice (not in this version)"])
    typed_tab, audio_tab = st.tabs(tab_labels)

    with typed_tab:
        text = st.text_area(
            "Your words",
            value=st.session_state["transcript"]
            if st.session_state["transcript_source"] != "audio"
            else "",
            height=160,
            placeholder="However much or little you want to say…",
            label_visibility="visible",
        )
        if st.button("Use this text"):
            if not text.strip():
                st.warning("There's nothing written yet.")
            else:
                st.session_state["transcript"] = text.strip()
                st.session_state["transcript_source"] = "typed"
                st.session_state["speech_bytes"] = None
                st.rerun()

    with audio_tab:
        if not voice.available:
            if voice.reason == "disabled-by-operator":
                st.info(runtime.OPERATOR_DISABLED_NOTICE)
            else:
                st.info(runtime.TEXT_ONLY_NOTICE)
            return
        st.info(
            "Speech-to-text runs on the machine hosting this app — the "
            "recording is not uploaded to any outside service. The temporary "
            "file is deleted as soon as transcription finishes, fails or is "
            "cancelled."
        )
        clip = None
        filename = ""
        if hasattr(st, "audio_input"):
            recorded = st.audio_input("Record a voice note")
            if recorded is not None:
                clip = recorded.getvalue()
                filename = "recording.wav"
        else:
            st.caption(
                "In-browser recording needs a newer Streamlit; upload a file "
                "instead."
            )

        uploaded = st.file_uploader(
            "…or upload an audio file",
            type=list(audio_mod.ALLOWED_EXTENSIONS),
            help=f"Up to {audio_mod.MAX_BYTES // 1_048_576} MB.",
        )
        if uploaded is not None:
            clip = uploaded.getvalue()
            filename = uploaded.name

        if clip is not None:
            check = audio_mod.validate(clip, filename)
            if not check.ok:
                st.error(check.message)
            elif st.button("Transcribe this recording", type="primary"):
                _transcribe(clip, check.extension)


def _transcribe(clip: bytes, extension: str) -> None:
    lang = languages.get(st.session_state["language"])
    try:
        with st.spinner("Loading the speech model (first time only)…"):
            model = _get_model(st.session_state["model_size"])
    except transcription.TranscriptionUnavailable as exc:
        st.error(str(exc))
        return

    try:
        with st.spinner("Transcribing locally…"):
            with audio_mod.temporary_audio(clip, extension) as path:
                result = transcription.transcribe(
                    model,
                    path,
                    language_hint=lang.whisper_code,
                    model_name=st.session_state["model_size"],
                )
    except (transcription.TranscriptionUnavailable,
            transcription.TranscriptionFailed) as exc:
        st.error(str(exc))
        return

    if result.is_empty:
        st.warning(
            "No speech was recognised in that clip. It may be too quiet, too "
            "short, or mostly background noise. Try again or type instead."
        )
        return

    st.session_state["transcript"] = result.text
    st.session_state["transcript_source"] = "audio"
    st.session_state["speech_bytes"] = None
    st.rerun()


# --------------------------------------------------------------------------
# Step 4 — review and edit
# --------------------------------------------------------------------------
def render_review() -> str:
    st.subheader("3. Check it says what you meant")
    if st.session_state["transcript_source"] == "audio":
        st.warning(copy.TRANSCRIPT_CAVEAT)

    edited = st.text_area(
        "Edit anything that's wrong",
        value=st.session_state["transcript"],
        height=160,
        key="review_box",
    )

    cols = st.columns(3)
    with cols[0]:
        if st.button("Save edits"):
            st.session_state["transcript"] = edited.strip()
            st.rerun()
    with cols[1]:
        if st.button("Start over"):
            clear_everything()
            st.rerun()
    with cols[2]:
        if st.button("Delete everything"):
            clear_everything()
            st.success("Cleared. Nothing was kept.")
            st.stop()

    # Language suggestion — a suggestion only.
    detection = languages.detect_language(st.session_state["transcript"])
    chosen = st.session_state["language"]
    if detection.is_confident and detection.language.code != chosen:
        st.info(
            f"This reads more like {detection.language.english_name} than "
            f"{languages.get(chosen).english_name}. You can change the "
            "language above if you'd like — we won't change it for you."
        )
    elif not detection.is_confident:
        note = languages.describe_detection(detection)
        if note:
            st.caption(note)

    return st.session_state["transcript"]


# --------------------------------------------------------------------------
# Step 5 — reflection and suggestions
# --------------------------------------------------------------------------
def render_reflection(text: str) -> None:
    st.subheader("4. Some things you might find useful")
    st.caption(copy.NOT_A_READING)

    summary = reflection.topics_summary(text)
    if summary:
        st.markdown(f"_{summary}_")
    else:
        st.markdown(
            "_Nothing in particular stood out to the word-matching in this "
            "app — which means very little. Here are some general prompts._"
        )

    st.markdown("**Questions you might sit with**")
    for prompt in reflection.reflection_prompts(text):
        st.markdown(f"- {prompt}")

    st.markdown("**Ideas other people have found helpful**")
    for suggestion in reflection.suggestions_for(text):
        st.markdown(
            f"<div class='mc-card'><h4>{suggestion.title}</h4>"
            f"{suggestion.body}<br>"
            f"<span class='mc-basis'>{suggestion.basis}</span></div>",
            unsafe_allow_html=True,
        )

    render_read_aloud(text)


def render_read_aloud(text: str) -> None:
    st.markdown("**Hear it read back (optional)**")
    code = st.session_state["language"]
    if not speech.can_speak(code):
        st.caption(speech.unsupported_reason(code))
        return

    st.caption(speech.EXTERNAL_NOTICE)
    if st.button("Send this text to Google and read it aloud"):
        try:
            with st.spinner("Contacting the speech service…"):
                result = speech.synthesize(text, code)
        except speech.SpeechUnavailable as exc:
            st.warning(str(exc))
            return
        except speech.SpeechFailed as exc:
            st.error(str(exc))
            return
        st.session_state["speech_bytes"] = result.audio

    if st.session_state["speech_bytes"]:
        st.audio(st.session_state["speech_bytes"], format="audio/mp3")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    if not st.session_state["onboarded"]:
        render_onboarding()
        return

    st.title(f"🌱 {copy.APP_NAME}")
    st.markdown(
        "<p class='mc-lede'>Not a test, not a diagnosis — just a place to "
        "think out loud.</p>",
        unsafe_allow_html=True,
    )
    render_urgent_help()

    render_language_picker()
    if not st.session_state["language"]:
        return

    st.divider()
    render_input()

    if st.session_state["transcript"]:
        st.divider()
        text = render_review()
        if text:
            st.divider()
            render_reflection(text)

    st.divider()
    with st.expander("How this app works, and what it can't do"):
        st.markdown(copy.WHAT_THIS_IS)
        if runtime.voice_support().available:
            st.markdown(copy.PRIVACY_SUMMARY)
            st.markdown(copy.HOSTING_CAVEAT)
        else:
            st.markdown(copy.PRIVACY_SUMMARY_TEXT_ONLY)


if __name__ == "__main__":
    main()
