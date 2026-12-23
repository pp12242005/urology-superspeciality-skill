"""Mobile-friendly Streamlit chat app for Urology Clinical Decision Support.

Loads the repository's root `SKILL.md` dynamically as Gemini's system instruction
so any updates committed to `SKILL.md` take effect automatically.

Configuration:
- Set `GEMINI_API_KEY` in `.streamlit/secrets.toml` locally or in Streamlit
  Community Cloud under App Settings -> Secrets.
- Never hardcode or commit API keys or patient-identifying information (PHI).
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Iterator

import streamlit as st
from google import genai
from google.genai import types

REPO_ROOT = Path(__file__).resolve().parent
SKILL_PATH = REPO_ROOT / "SKILL.md"
MODEL_NAME = "gemini-4-hydrogen"

SAMPLE_PROMPTS: list[tuple[str, str]] = [
    (
        "Obstructing Stone + Fever (Emergency)",
        "A 62-year-old diabetic man on aspirin presents with right flank pain, "
        "fever of 39°C, and a 9 mm obstructing proximal ureteral stone on CT. "
        "eGFR is 42. What are the differential diagnoses and next steps?",
    ),
    (
        "BPH / LUTS + Cataract Surgery",
        "A 68-year-old man with bothersome LUTS/BPH (weak stream, nocturia) is "
        "scheduled for cataract surgery and asks about medication risks and "
        "whether HoLEP or Aquablation makes more sense. How should we counsel him?",
    ),
    (
        "High-Risk NMIBC After BCG",
        "A 71-year-old former smoker has recurrent high-grade Ta NMIBC after "
        "induction BCG. What does the 2026 AUA/SUO and EAU guidance highlight "
        "for risk stratification, restaging, and bladder-sparing options?",
    ),
]


def load_skill_instruction(path: Path) -> tuple[str, float]:
    """Read SKILL.md directly from the repo root (auto-reflects file edits)."""
    if not path.exists():
        raise FileNotFoundError(f"Missing required system instruction file: {path.name}")
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"{path.name} exists but is empty.")
    return content, path.stat().st_mtime


def get_api_key() -> str | None:
    """Read GEMINI_API_KEY exclusively from st.secrets."""
    try:
        key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None
    if not isinstance(key, str) or not key.strip():
        return None
    return key.strip()


def build_contents(messages: list[dict[str, str]]) -> list[types.Content]:
    """Convert st.session_state chat history into google-genai Content objects."""
    contents: list[types.Content] = []
    for msg in messages:
        role = "user" if msg.get("role") == "user" else "model"
        text = str(msg.get("content") or "").strip()
        if text:
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text)],
                )
            )
    return contents


def stream_gemini_response(
    client: genai.Client,
    system_instruction: str,
    messages: list[dict[str, str]],
) -> Iterator[str]:
    """Stream text chunks from Gemini using SKILL.md as system_instruction."""
    response_stream = client.models.generate_content_stream(
        model=MODEL_NAME,
        contents=build_contents(messages),
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
        ),
    )
    for chunk in response_stream:
        text = getattr(chunk, "text", None)
        if text:
            yield text


def reset_chat() -> None:
    """Clear conversation state for a new clinical case."""
    st.session_state.messages = []
    st.session_state.pending_prompt = None


def inject_mobile_css() -> None:
    """Apply lightweight, theme-safe spacing and mobile-friendly styles."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 5rem;
            max-width: 780px;
        }
        .disclaimer-banner {
            border-left: 4px solid #c62828;
            background-color: rgba(198, 40, 40, 0.08);
            padding: 0.85rem 1rem;
            border-radius: 0.45rem;
            margin: 0.5rem 0 1rem 0;
            font-size: 0.92rem;
            line-height: 1.45;
        }
        .disclaimer-banner strong {
            color: inherit;
        }
        div.stButton > button {
            width: 100%;
            text-align: left;
            white-space: normal;
            height: auto;
            min-height: 2.75rem;
            padding: 0.6rem 0.85rem;
            line-height: 1.35;
        }
        @media (max-width: 640px) {
            .block-container {
                padding-left: 0.85rem;
                padding-right: 0.85rem;
                padding-top: 1rem;
            }
            h1 {
                font-size: 1.65rem !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="Urology Clinical Decision Support",
        page_icon="🩺",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    inject_mobile_css()

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None

    st.title("Urology Clinical Decision Support")
    st.markdown(
        """
        <div class="disclaimer-banner" role="alert">
            <strong>⚠️ Clinical Disclaimer &amp; Zero-PHI Notice:</strong>
            This tool provides AI-generated clinical decision support for informational
            and educational use only. <strong>A qualified urologist makes all final
            diagnostic, dosing, and surgical decisions.</strong>
            <strong>NEVER enter patient names, dates of birth, MRNs, phone numbers,
            or any patient-identifying information (zero PHI).</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        system_instruction, skill_mtime = load_skill_instruction(SKILL_PATH)
    except Exception as exc:
        st.error(f"Could not load `SKILL.md` from the repository root: {exc}")
        st.stop()

    skill_updated = dt.datetime.fromtimestamp(
        skill_mtime, tz=dt.timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    with st.sidebar:
        st.header("Session Controls")
        if st.button("New Case / Clear Chat", type="primary"):
            reset_chat()
            st.rerun()

        st.divider()
        st.caption(f"**Model:** `{MODEL_NAME}`")
        st.caption(f"**Knowledge Base:** `SKILL.md` ({len(system_instruction):,} chars)")
        st.caption(f"**SKILL.md Updated:** {skill_updated}")
        st.caption(
            "Do not submit patient-identifying information (PHI). "
            "Conversations stay in session memory only and are cleared on reset."
        )

    api_key = get_api_key()
    if not api_key:
        st.error(
            "**Missing API Key:** `GEMINI_API_KEY` was not found in `st.secrets`.\n\n"
            "- **Local run:** Create `.streamlit/secrets.toml` with:\n"
            "  ```toml\n"
            '  GEMINI_API_KEY = "your-gemini-api-key"\n'
            "  ```\n"
            "- **Streamlit Community Cloud:** Open **App Settings → Secrets** and add "
            '`GEMINI_API_KEY = "your-gemini-api-key"`.\n\n'
            "Never commit `.streamlit/secrets.toml` or paste API keys into source files."
        )
        st.stop()

    client = genai.Client(api_key=api_key)

    # Show sample cases when starting a fresh conversation so first-time users
    # can test the decision-support workflow with one tap.
    if not st.session_state.messages and not st.session_state.pending_prompt:
        st.markdown("#### Try a sample clinical case (no PHI)")
        for idx, (label, prompt_text) in enumerate(SAMPLE_PROMPTS):
            if st.button(f"{label} — {prompt_text[:88]}…", key=f"sample_{idx}"):
                st.session_state.pending_prompt = prompt_text
                st.rerun()

    # Render existing conversation history.
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Determine next prompt (either from a clicked sample button or chat input).
    typed_prompt = st.chat_input(
        "Ask a urology clinical question (no patient names or PHI)..."
    )
    user_prompt = typed_prompt or st.session_state.pending_prompt
    if st.session_state.pending_prompt:
        st.session_state.pending_prompt = None

    if user_prompt:
        user_prompt = user_prompt.strip()
        if user_prompt:
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)

            with st.chat_message("assistant"):
                try:
                    full_reply = st.write_stream(
                        stream_gemini_response(
                            client=client,
                            system_instruction=system_instruction,
                            messages=st.session_state.messages,
                        )
                    )
                except Exception as exc:
                    st.error(
                        f"Unable to generate a response from `{MODEL_NAME}`: {exc}\n\n"
                        "Please verify your `GEMINI_API_KEY`, free-tier quota, "
                        "and network connectivity, then try again."
                    )
                    # Remove unanswered prompt so retrying stays clean.
                    st.session_state.messages.pop()
                    return

                reply_text = str(full_reply or "").strip()
                if reply_text:
                    st.session_state.messages.append(
                        {"role": "assistant", "content": reply_text}
                    )
                else:
                    st.warning("The model returned an empty response. Please try again.")
                    st.session_state.messages.pop()


if __name__ == "__main__":
    main()
