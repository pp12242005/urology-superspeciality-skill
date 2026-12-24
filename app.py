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
import time
from pathlib import Path
from typing import Iterator

import streamlit as st
from google import genai
from google.genai import types

REPO_ROOT = Path(__file__).resolve().parent
SKILL_PATH = REPO_ROOT / "SKILL.md"
PRIMARY_MODEL = "gemini-4-hydrogen"
FALLBACK_MODELS: list[str] = [
    PRIMARY_MODEL,
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
]
AUTO_MODEL_LABEL = "Auto (recommended)"
THINKING_DEPTH_OPTIONS: dict[str, str] = {
    "Standard (high)": "high",
    "Deep Case Analysis (xhigh)": "xhigh",
}
DEFAULT_DEPTH_LABEL = "Deep Case Analysis (xhigh)"
BACKUP_MODEL_WARNING = (
    "Primary reasoning model was busy; generated with backup model — "
    "double-check treatment selection or retry when available."
)
RETRY_BACKOFF_SECONDS = 2.0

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


class APIAuthError(RuntimeError):
    """Raised immediately on 401/403 authentication or authorization failures."""


class AllModelsFailedError(RuntimeError):
    """Raised when every model in the fallback chain fails."""

    def __init__(self, failures: list[tuple[str, str, str]]) -> None:
        self.failures = failures
        super().__init__("All models in the fallback chain failed.")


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


def build_model_chain(selected_option: str) -> list[str]:
    """Return ordered model fallback chain starting with the user's choice."""
    if selected_option == AUTO_MODEL_LABEL or selected_option not in FALLBACK_MODELS:
        return list(FALLBACK_MODELS)
    return [selected_option] + [m for m in FALLBACK_MODELS if m != selected_option]


def classify_api_error(exc: Exception) -> str:
    """Classify Gemini API exceptions into auth, rate_limit, transient, or other."""
    status = getattr(exc, "code", None)
    if status is None:
        status = getattr(exc, "status_code", None)
    msg = str(exc).lower()

    if status in (401, 403) or any(
        token in msg
        for token in (
            "401",
            "403",
            "api key not valid",
            "invalid api key",
            "unauthenticated",
            "permission_denied",
            "permission denied",
        )
    ):
        return "auth"

    if status == 429 or any(
        token in msg
        for token in ("429", "resource_exhausted", "quota", "rate limit", "too many requests")
    ):
        return "rate_limit"

    if status in (500, 502, 503, 504) or any(
        token in msg
        for token in (
            "503",
            "unavailable",
            "high demand",
            "overloaded",
            "500",
            "502",
            "504",
            "deadline_exceeded",
            "internal error",
            "temporarily",
            "server error",
        )
    ):
        return "transient"

    return "other"


def format_failure_message(failures: list[tuple[str, str, str]]) -> str:
    """Build a clear, differentiated error message after exhausting fallback models."""
    kinds = {kind for _, kind, _ in failures}
    details = "\n".join(f"- `{model}` ({kind}): {err}" for model, kind, err in failures)

    if kinds == {"transient"}:
        headline = (
            "**Temporary Server Overload (503 / Unavailable):** "
            "Google's Gemini servers are currently experiencing high demand across all "
            "fallback models. Please wait a moment and try again."
        )
    elif kinds == {"rate_limit"}:
        headline = (
            "**Rate / Quota Limit Reached (429):** "
            "Your free-tier API key has hit its request or daily quota across all "
            "fallback models. Please wait before retrying or check your Google AI Studio quota."
        )
    elif "transient" in kinds and "rate_limit" in kinds:
        headline = (
            "**Service Temporarily Unavailable / Quota Reached (503 / 429):** "
            "All fallback models were either overloaded by high demand (`503`) or "
            "rate/quota-limited (`429`). Please wait a minute and try again."
        )
    else:
        headline = (
            "**Unable to Generate a Response:** "
            "Every model in the fallback chain failed. See attempt details below."
        )

    return f"{headline}\n\n**Attempted models:**\n{details}"


def format_auth_error(exc: Exception) -> str:
    """Build a clear error message for 401/403 authentication errors."""
    return (
        "**Invalid or Unauthorized API Key (401 / 403):** "
        "Your `GEMINI_API_KEY` was rejected by the Gemini API. "
        "Verify the key in `.streamlit/secrets.toml` (local) or "
        "**App Settings → Secrets** (Streamlit Community Cloud) and ensure the "
        "Generative Language API is enabled.\n\n"
        f"Details: `{exc}`"
    )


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


def resolve_thinking_level(level: str):
    """Use native types.ThinkingLevel enum when available to avoid Pydantic warnings."""
    normalized = (level or "high").strip().upper()
    thinking_enum = getattr(types, "ThinkingLevel", None)
    if thinking_enum is not None and hasattr(thinking_enum, normalized):
        return getattr(thinking_enum, normalized)
    return normalized


def build_generate_config(
    model_name: str,
    system_instruction: str,
    thinking_level: str,
) -> types.GenerateContentConfig:
    """Build GenerateContentConfig safely per model.

    For gemini-4-hydrogen, passes only `system_instruction` and
    `thinking_config=ThinkingConfig(thinking_level=...)` — never `temperature`,
    `top_p`, `top_k`, or deprecated `thinking_budget`.
    Backup models omit `thinking_config` so `xhigh` never triggers HTTP 400.
    """
    if model_name == PRIMARY_MODEL:
        return types.GenerateContentConfig(
            system_instruction=system_instruction,
            thinking_config=types.ThinkingConfig(
                thinking_level=resolve_thinking_level(thinking_level)
            ),
        )
    return types.GenerateContentConfig(
        system_instruction=system_instruction,
    )


def open_verified_stream(
    client: genai.Client,
    model_name: str,
    system_instruction: str,
    messages: list[dict[str, str]],
    thinking_level: str = "xhigh",
) -> Iterator[str]:
    """Open a streaming request and verify the first non-empty chunk before returning."""
    raw_stream = client.models.generate_content_stream(
        model=model_name,
        contents=build_contents(messages),
        config=build_generate_config(
            model_name=model_name,
            system_instruction=system_instruction,
            thinking_level=thinking_level,
        ),
    )
    iterator = iter(raw_stream)
    first_text: str | None = None
    for chunk in iterator:
        text = getattr(chunk, "text", None)
        if text:
            first_text = text
            break

    if not first_text:
        raise RuntimeError(f"Model `{model_name}` returned an empty response.")

    def _remaining() -> Iterator[str]:
        yield first_text
        for chunk in iterator:
            text = getattr(chunk, "text", None)
            if text:
                yield text

    return _remaining()


def acquire_response_stream(
    client: genai.Client,
    system_instruction: str,
    messages: list[dict[str, str]],
    model_chain: list[str],
    thinking_level: str = "xhigh",
    backoff_seconds: float = RETRY_BACKOFF_SECONDS,
) -> tuple[str, Iterator[str], list[tuple[str, str, str]]]:
    """Try each model in order; retry once on transient 503/server errors."""
    failures: list[tuple[str, str, str]] = []

    for model_name in model_chain:
        for attempt in range(2):
            try:
                stream = open_verified_stream(
                    client=client,
                    model_name=model_name,
                    system_instruction=system_instruction,
                    messages=messages,
                    thinking_level=thinking_level,
                )
                return model_name, stream, failures
            except Exception as exc:
                kind = classify_api_error(exc)
                if kind == "auth":
                    raise APIAuthError(str(exc)) from exc
                if kind == "transient" and attempt == 0:
                    time.sleep(backoff_seconds)
                    continue
                failures.append((model_name, kind, str(exc)))
                break

    raise AllModelsFailedError(failures)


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
        selected_model_option = st.selectbox(
            "Model",
            options=[AUTO_MODEL_LABEL, *FALLBACK_MODELS],
            index=0,
            help=(
                "Auto tries models in order and retries once on temporary 503 overload "
                "before falling back to the next free-tier model."
            ),
        )
        model_chain = build_model_chain(selected_model_option)

        selected_depth_label = st.radio(
            "Analysis Depth",
            options=list(THINKING_DEPTH_OPTIONS.keys()),
            index=list(THINKING_DEPTH_OPTIONS.keys()).index(DEFAULT_DEPTH_LABEL),
            help=(
                "Controls thinking_level for gemini-4-hydrogen. "
                "Deep Case Analysis (xhigh) improves multi-step treatment planning "
                "and case-fit checks (longer wait than high)."
            ),
        )
        selected_thinking_level = THINKING_DEPTH_OPTIONS[selected_depth_label]

        st.caption(f"**Primary:** `{model_chain[0]}`")
        if model_chain[0] == PRIMARY_MODEL:
            st.caption(f"**Thinking Level:** `{selected_thinking_level}`")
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

    # Render existing conversation history with backup warnings and model captions.
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("model"):
                used = msg["model"]
                if used != PRIMARY_MODEL:
                    st.warning(BACKUP_MODEL_WARNING)
                depth = msg.get("thinking_level")
                caption = f"Model: {used} ({depth})" if used == PRIMARY_MODEL and depth else f"Model: {used}"
                st.caption(caption)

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
                    spinner_text = (
                        "Running deep case analysis..."
                        if selected_thinking_level == "xhigh" and model_chain[0] == PRIMARY_MODEL
                        else "Consulting verified urology guidelines..."
                    )
                    with st.spinner(spinner_text):
                        used_model, stream, _ = acquire_response_stream(
                            client=client,
                            system_instruction=system_instruction,
                            messages=st.session_state.messages,
                            model_chain=model_chain,
                            thinking_level=selected_thinking_level,
                        )
                except APIAuthError as exc:
                    st.error(format_auth_error(exc))
                    st.session_state.messages.pop()
                    return
                except AllModelsFailedError as exc:
                    st.error(format_failure_message(exc.failures))
                    st.session_state.messages.pop()
                    return

                try:
                    full_reply = st.write_stream(stream)
                except Exception as exc:
                    kind = classify_api_error(exc)
                    if kind == "auth":
                        st.error(format_auth_error(exc))
                    else:
                        st.error(
                            format_failure_message([(used_model, kind, str(exc))])
                        )
                    st.session_state.messages.pop()
                    return

                reply_text = str(full_reply or "").strip()
                if reply_text:
                    if used_model != PRIMARY_MODEL:
                        st.warning(BACKUP_MODEL_WARNING)
                    saved_depth = selected_thinking_level if used_model == PRIMARY_MODEL else None
                    caption = (
                        f"Model: {used_model} ({saved_depth})"
                        if saved_depth
                        else f"Model: {used_model}"
                    )
                    st.caption(caption)
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": reply_text,
                            "model": used_model,
                            "thinking_level": saved_depth,
                        }
                    )
                else:
                    st.warning("The model returned an empty response. Please try again.")
                    st.session_state.messages.pop()


if __name__ == "__main__":
    main()
