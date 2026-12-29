# MindCare — a multilingual student wellbeing companion

A small Streamlit app where a student can type or speak about how things are
going, read back what they said, and see general wellbeing suggestions and
support options.

> **This is not a screening, diagnostic or crisis tool.** It does not score
> stress, assess risk, or infer anything about a person's mental state from
> their words, voice, accent or speech patterns. It cannot do those things, and
> it does not pretend to. No clinician has reviewed this app.

---

## What changed, and why

The earlier version classified free text into **"Low / Medium / High Stress"**
with a short keyword list, flagged a "crisis" from six words, and sent the
user's own transcript to Google's text-to-speech service without saying so.
All three were removed:

| Removed | Replaced with |
|---|---|
| `classify_stress()` producing a stress level | Topic *matching* on the words the user wrote, labelled in the UI as word-matching and nothing more |
| `crisis_detect()` keyword "detection" | An always-visible, user-initiated **"Getting help right now"** panel. The app never claims to know whether someone is in danger |
| `langid` result silently defaulting to English | Explicit user language choice; detection only *suggests* and reports "unknown" rather than guessing |
| Transcript sent to gTTS automatically, always with `lang="en"` | Read-aloud is opt-in per use, states the transfer to Google first, uses the chosen language's voice, and is **disabled for Hinglish** because no accurate voice exists |
| `tempfile(delete=False)` files left on disk | A context manager that deletes the temp file on success, failure and cancellation |
| Unsourced helpline numbers | Resources with named sources and a last-checked date; regions we have not checked point to maintained directories instead |

## Running it

```bash
git clone https://github.com/Assrar2007/Multilingual-Voice-Based-Mental-Health-Screening-Assistant-for-Students.git
cd Multilingual-Voice-Based-Mental-Health-Screening-Assistant-for-Students
python -m venv .venv && .venv\Scripts\activate      # Windows PowerShell
pip install -r requirements.txt
streamlit run app.py
```

Whisper needs the **ffmpeg binary** on `PATH` (`winget install ffmpeg`, or
`apt install ffmpeg`). Without it, audio transcription fails with a clear
message and typing still works. Without `langid`, the language *suggestion* is
skipped and the app still works.

Tests: `pip install -r requirements-dev.txt && python -m pytest`

## How your data is handled

| Step | Where it happens | Leaves the machine? |
|---|---|---|
| Typing | In the browser, held in Streamlit session state | No |
| Recording / upload | Sent to the Streamlit **server process** | Leaves your device if the app is hosted elsewhere |
| Transcription (Whisper) | Locally, in the server process | **No** |
| Topic matching, prompts, suggestions | Locally, pure Python | **No** |
| Resource lookup | Static data in `mindcare/resources.py` | **No** |
| Read-aloud (gTTS) | Google Translate TTS endpoint | **Yes — only when you press the button**, after a notice naming Google |

- Nothing is written to a database, log or file. The only disk write is the
  temporary audio file, deleted in a `finally` block on every path.
- Uploads are capped at 25 MB, checked by extension *and* magic bytes.
- No account, no profile, no history, no longitudinal tracking, no score.
- Location is never inferred. The region selector is manual and optional.

**Hosting matters.** On Streamlit Community Cloud, "runs locally" means on
Streamlit's server, not the student's device, and audio is uploaded there.
If you deploy it for real students, say so prominently, or host it somewhere
your institution controls.

## Languages: what works and what doesn't

| Language | Transcription | Read-aloud | Honest limits |
|---|---|---|---|
| English | Whisper `tiny`, best accuracy of the four | gTTS `en` | Still mishears names, slang, borrowed words |
| Hindi (हिन्दी) | Whisper `hi` | gTTS `hi` | Best with Devanagari; degrades on mixed speech |
| Hinglish | Whisper `hi` — **often wrong** | **Off** | No model is trained on Hinglish. Roman-script Hindi words are frequently mis-rendered. Read-aloud is disabled rather than mangled by an English or Hindi voice |
| Tamil (தமிழ்) | Whisper `ta` | gTTS `ta` | Noticeably less accurate than English, worse with noise or code-switching |

Language is **chosen by the user**, never inferred from location or identity.
Automatic detection runs only to *suggest* a change, refuses to answer on text
under 12 characters, on mixed-script text, and below a confidence floor, and
reports an unsupported language as unsupported — never as English.

The accuracy claims above are relative and qualitative. **No benchmark was run
for this project**, and no native-speaker review of the Hindi or Tamil copy has
taken place.

## Crisis and support resources

`mindcare/resources.py` holds every entry with a `source` field and a module
level `LAST_CHECKED` date, both shown in the UI.

- **India** — Tele-MANAS `14416` / `1800-891-4416` (Ministry of Health and
  Family Welfare, NIMHANS nodal centre) and emergency `112` (ERSS).
  Checked 2026-12-28 against public government information.
- **Anywhere else** — [findahelpline.com](https://findahelpline.com/)
  (ThroughLine) and the
  [IASP crisis centre directory](https://www.iasp.info/crisis-centres/).
  Individual country listings in those directories were **not** verified here;
  they are maintained by those organisations, not by this project.

"Checked" means the numbers were looked up against the named public sources on
that date. It does not mean the services were called, nor that any clinician,
institution or helpline has endorsed this app. **Re-check and update
`LAST_CHECKED` before deploying.**

## Deploying it

The repository now carries the config a host needs, but **nothing deploys
automatically**. There is no CI, no webhook, no Dockerfile and no linked
hosting app — pushing to `main` publishes nothing by itself.

| File | What it does |
|---|---|
| `requirements.txt` | **Text-only** by default: streamlit, langid, gTTS. No torch, no Whisper |
| `requirements-voice.txt` | Adds CPU-only torch and Whisper, for **local** installs |
| `.streamlit/config.toml` | `gatherUsageStats = false`, `maxUploadSize = 25` (matching `mindcare.audio.MAX_BYTES`), theme colours |

### Why the hosted build has no voice input

Two independent reasons, both decisive:

1. **Privacy.** Hosted, a recording is uploaded to that server and transcribed
   there. The app tells students their words stay with them; shipping voice on
   a third-party host would make that false.
2. **Memory.** Measured on a real run: torch 205 MB, + Whisper `tiny` 460 MB,
   491 MB after transcribing, ~650 MB once Streamlit is counted — against
   Community Cloud's documented floor of roughly 690 MB.

So the hosted build hides the Voice tab and says why, and its privacy text
drops every mention of transcription. `mindcare/runtime.py` decides this: it
offers voice only when `whisper` and `torch` are importable. Set
`MINDCARE_VOICE=0` to force it off where they are installed, or `=1` to force
it on.

### To put it on Streamlit Community Cloud (needs your own account)

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with the GitHub
   account that owns this repo.
2. **Create app** → **Deploy a public app from GitHub**.
3. Repository: this one. Branch: `main`. Main file path: `app.py`.
4. **Deploy**. The first build installs ffmpeg and downloads torch, so expect
   several minutes.

After that, pushes to `main` do trigger a rebuild — but only once the app
exists and is linked. Nobody but the repository owner can create that link.

> **Read this before deploying for real students.** On a hosted deployment,
> voice recordings are **uploaded to and transcribed on the host**, not on the
> student's device. The app says "runs on the machine hosting this app" and
> warns about this, but you are then the data controller for whatever students
> record. Community Cloud apps are public by default. Consider shipping the
> hosted build as **text-only** — or host it where your institution controls
> the server.

Community Cloud memory is limited (the docs quote roughly 690 MB to 2.7 GB,
"as of February 2024", and say it may change without notice). Whisper `tiny`
is the default partly for that reason; `small` may exceed the limit.

## Project layout

```
app.py                     Streamlit UI and flow only
mindcare/languages.py      Language registry, selection, non-guessing detection
mindcare/audio.py          Size/type validation, temp-file lifecycle
mindcare/transcription.py  Whisper wrapper, lazy load, typed errors
mindcare/reflection.py     Topic matching, prompts, suggestions (no scoring)
mindcare/resources.py      Support resources with provenance
mindcare/speech.py         Opt-in gTTS, in-memory only
mindcare/ui_text.py        User-facing copy
mindcare/runtime.py        Whether this build offers voice input, and why not
tests/                     61 tests, no network or model needed
```

The Whisper model is loaded through `@st.cache_resource`, so it is not
reloaded on each rerun.

## Accessibility

Single-column layout under 46rem, ~1.02rem base text with 1.65 line height,
AA-contrast colours in light and dark, visible 3px focus rings, native
Streamlit controls (so keyboard and screen-reader behaviour is preserved), and
`prefers-reduced-motion` honoured.

Not verified: no screen-reader pass (NVDA/JAWS/VoiceOver) and no automated
axe/Lighthouse audit have been run.

## Troubleshooting

| Problem | Fix |
|---|---|
| "ffmpeg was not found" | Install ffmpeg and restart the app |
| "The speech model could not be loaded" | `pip install openai-whisper torch`; first run downloads ~75 MB |
| No record button | Streamlit < 1.41 — upgrade, or use the file uploader |
| "Automatic language detection is not installed" | `pip install langid` (optional) |
| Read-aloud fails | Needs internet; Google's endpoint may rate-limit. Text is unaffected |
| Tamil/Hindi transcription is poor | Expected with the `tiny` model — change `model_size` in session state to `small` for better accuracy and slower runs |

## What has actually been verified

Run on 2026-12-28, on Windows 11 / Python 3.14:

- **52 tests pass** (`python -m pytest`).
- **Real voice pipeline**, end to end through the UI: an mp3 uploaded to the
  Voice tab was transcribed by Whisper `tiny` to exactly
  `"I have exams next week and I have not been sleeping well."`, appeared in
  the editable review box, and produced topic matching and suggestions.
- **Temp-file cleanup under real use**: no audio file remained in the system
  temp directory after a genuine upload-and-transcribe cycle.
- **Read-aloud against the live Google endpoint** — gTTS returned real audio.
- **Language detection against the real `langid` model**: English, Hindi and
  Tamil each score 1.000 and are suggested. French is reported as unsupported.
  Roman-script Hinglish is detected as Swahili by `langid` and is therefore
  also reported as unsupported — which is the intended behaviour, and a good
  illustration of why this app never falls back to English.
- **Dependency resolution in a clean virtualenv** (`pip --dry-run`): no
  conflicts, `torch 2.16.0+cpu`. Run on Windows; Linux may differ.

Still **not** verified: no native-speaker review of the Hindi or Tamil copy,
no word-error-rate benchmark, no screen-reader or axe audit, no deployment to
a hosted environment, and no clinical or institutional review.

## Known limitations

- Topic matching is literal substring matching. It misses anything phrased
  differently and matches words used in other senses. It is shown as such.
- The `tiny` Whisper model is the default for speed; accuracy on Hindi and
  Tamil is limited.
- Only India has checked, region-specific numbers.
- No clinical, legal or institutional review. No evidence of efficacy is
  claimed for anything in the app.
