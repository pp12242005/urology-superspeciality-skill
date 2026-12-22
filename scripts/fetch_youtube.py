#!/usr/bin/env python3
"""Fetch top 20 recent high-authority urology YouTube transcripts.

Uses `yt-dlp` to verify metadata (title, channel, publish date, duration, URL)
and fetches real transcripts using `yt-dlp` (`json3` captions) and/or
`youtube-transcript-api`. Videos published outside the rolling 12-month window,
age-gated, or lacking an accessible transcript are never fabricated or
summarized; failures are logged with exact error details to
`logs/failed_sources.md`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    CouldNotRetrieveTranscript,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPTS_DIR = REPO_ROOT / "data" / "youtube_transcripts"
ACCESSED_LOG = REPO_ROOT / "logs" / "accessed_sources.md"
FAILED_LOG = REPO_ROOT / "logs" / "failed_sources.md"

# Curated high-authority candidates across all requested superspeciality domains.
# Every candidate is verified live via yt-dlp for exact publish date, channel,
# duration, and transcript availability before inclusion.
CANDIDATE_VIDEOS: list[tuple[str, str]] = [
    # Endourology (RIRS, PCNL, FANS)
    ("JcfB1mxcaoc", "Endourology"),
    ("ISgE2kNYl3Q", "Endourology (RIRS / FANS)"),
    ("7_Jf0Zhvbfk", "Endourology (Supine mini-PCNL)"),
    ("wN71_ai8AQ4", "Endourology (FANS)"),
    ("61LoMoeJXsM", "Endourology (FANS)"),  # expected TranscriptsDisabled -> logged
    # BPH Surgery (HoLEP, ThuLEP, Aquablation, AUA/EAU Guidelines)
    ("RPAAcZrcutQ", "BPH Surgery"),
    ("H4mH0PbVHUM", "BPH Guidelines & Surgery"),
    ("X5uPGIBXiYQ", "BPH / Male LUTS Guidelines"),
    ("KA4K3uyRaGc", "BPH Surgery (Aquablation)"),
    ("zgLSkp0-2Nw", "BPH Surgery (HoLEP vs Aquablation)"),
    ("x4YGvFzRjEs", "BPH Surgery (ThuLEP)"),
    # Urologic Oncology (NMIBC, MIBC, Prostate, Renal)
    ("tPnzzQxpzII", "Urologic Oncology (NMIBC)"),
    ("zj3OCHVco9E", "Urologic Oncology (NMIBC)"),
    ("-i1IxUnTFck", "Urologic Oncology (MIBC)"),
    ("0XIuOa5xbSA", "Urologic Oncology (MIBC)"),
    ("NteuIcZpBgI", "Urologic Oncology (Advanced Prostate Cancer)"),
    ("Zaky5rFx7bk", "Urologic Oncology (Prostate Cancer PARP)"),
    ("S1L_pJl2IkA", "Urologic Oncology (Prostate Cancer Biomarkers)"),
    ("-m16G0TTJG4", "Urologic Oncology (Renal Cancer)"),
    ("QMx-Xe9l18M", "Urologic Oncology (Renal Cell Carcinoma)"),
    # Reconstructive Urology & Advanced Urinary Tract Surgery
    ("xPjq3W9e1_M", "Advanced Urinary Tract Surgery (Urinary Diversion)"),
    ("T5rqUgFM1xE", "Reconstructive Urology"),
    ("F_-llWo8enM", "Reconstructive Urology (BMG Urethroplasty)"),
    ("B4Eit_p9Z0Q", "Reconstructive Urology (Urethral Stricture)"),
    ("DWVyjbMWZ6Y", "Advanced Urinary Tract Surgery (RAPN)"),
    ("XLPsslB77rY", "Advanced Urinary Tract Surgery (Robotic Cystectomy)"),
    ("fEdAnPSjD3U", "Advanced Urinary Tract Surgery (EAU26 Live Surgery)"),
    ("v-3wXzqgtz0", "BPH Surgery (ThuLEP)"),  # expected TranscriptsDisabled -> logged
]

AUTHORITY_KEYWORDS = (
    "auauniversity",
    "american urological",
    "european association of urology",
    "uroweb",
    "urological society of india",
    "backtable",
    "urotoday",
    "grand rounds in urology",
    "mayo clinic",
    "cleveland clinic",
    "johns hopkins",
    "memorial sloan",
    "yalemedicine",
    "yale medicine",
    "uf health",
)


def utc_now_str() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def md_escape(value: str) -> str:
    return " ".join(str(value or "").replace("|", "\\|").splitlines()).strip()


def format_upload_date(raw: str | None) -> str:
    if not raw or len(raw) != 8:
        return "unknown"
    return f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]}"


def authority_score(channel: str) -> int:
    lower = (channel or "").lower()
    if any(k in lower for k in ("auauniversity", "american urological", "european association of urology", "uroweb")):
        return 3
    if any(k in lower for k in AUTHORITY_KEYWORDS):
        return 2
    return 1


def fetch_video_metadata(video_id: str) -> dict[str, Any]:
    url = f"https://www.youtube.com/watch?v={video_id}"
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 20,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if not info:
        raise RuntimeError("yt-dlp returned empty metadata")
    return info


def parse_json3_subtitles(path: Path) -> tuple[list[str], str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    snippets: list[str] = []
    for event in data.get("events", []):
        segs = event.get("segs")
        if not segs:
            continue
        line = "".join(seg.get("utf8", "") for seg in segs)
        line = html.unescape(re.sub(r"\s+", " ", line)).strip()
        if line and line != "[Music]" and line != "[music]":
            snippets.append(line)
    full_text = re.sub(r"\s+", " ", " ".join(snippets)).strip()
    return snippets, full_text


def fetch_transcript_ytdlp(video_id: str, meta: dict[str, Any]) -> dict[str, Any]:
    """Download public captions via yt-dlp in json3 format (manual preferred over auto)."""
    manual_subs = meta.get("subtitles") or {}
    auto_subs = meta.get("automatic_captions") or {}

    preferred_langs = ["en", "en-orig", "en-US", "en-GB"]
    target_lang: str | None = None
    is_generated = False

    for lang in preferred_langs:
        if lang in manual_subs:
            target_lang = lang
            is_generated = False
            break
    if not target_lang:
        for lang in preferred_langs:
            if lang in auto_subs:
                target_lang = lang
                is_generated = True
                break
    if not target_lang:
        # Fallback to first available non-translation caption track if manual exists
        if manual_subs:
            target_lang = next(iter(manual_subs.keys()))
            is_generated = False
        elif auto_subs:
            target_lang = next(iter(auto_subs.keys()))
            is_generated = True

    if not target_lang:
        raise NoTranscriptFound(video_id, preferred_langs, "No manual or automatic captions listed by yt-dlp")

    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as td:
        opts = {
            "skip_download": True,
            "writesubtitles": not is_generated,
            "writeautomaticsub": is_generated,
            "subtitleslangs": [target_lang],
            "subtitlesformat": "json3",
            "outtmpl": f"{td}/%(id)s.%(ext)s",
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 20,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)

        candidates = list(Path(td).glob("*.json3"))
        if not candidates:
            raise RuntimeError(f"yt-dlp did not produce a .json3 caption file for lang={target_lang}")
        snippets, full_text = parse_json3_subtitles(candidates[0])
        if not full_text:
            raise RuntimeError(f"Parsed caption file for lang={target_lang} was empty")

    return {
        "language": target_lang,
        "language_code": target_lang,
        "is_generated": is_generated,
        "snippet_count": len(snippets),
        "source_method": "yt-dlp-json3",
        "full_text": full_text,
    }


def fetch_transcript(video_id: str, meta: dict[str, Any]) -> dict[str, Any]:
    """Fetch real transcript via yt-dlp json3 (primary) or youtube-transcript-api."""
    ytdlp_error: Exception | None = None
    try:
        return fetch_transcript_ytdlp(video_id, meta)
    except Exception as exc:
        ytdlp_error = exc

    # Secondary attempt via youtube-transcript-api
    api = YouTubeTranscriptApi()
    try:
        fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
        snippets = [s.text.strip() for s in fetched if getattr(s, "text", "").strip()]
        full_text = re.sub(r"\s+", " ", " ".join(snippets)).strip()
        if not full_text:
            raise RuntimeError("Transcript fetched successfully but contained empty text")
        return {
            "language": getattr(fetched, "language", "unknown"),
            "language_code": getattr(fetched, "language_code", "unknown"),
            "is_generated": bool(getattr(fetched, "is_generated", True)),
            "snippet_count": len(snippets),
            "source_method": "youtube-transcript-api",
            "full_text": full_text,
        }
    except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable, CouldNotRetrieveTranscript, RequestBlocked) as exc:
        raise RuntimeError(
            f"yt-dlp: {type(ytdlp_error).__name__}: {ytdlp_error} | "
            f"youtube-transcript-api: {type(exc).__name__}: {str(exc).splitlines()[0]}"
        ) from exc


def remove_existing_youtube_log_rows(path: Path) -> str:
    if not path.exists():
        return ""
    kept = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "_No sources logged yet_" in line or "_No failures logged yet_" in line:
            continue
        if "| YouTube Transcript |" in line or "| YouTube Video |" in line:
            continue
        kept.append(line)
    return "\n".join(kept).rstrip()


def write_logs(accessed_rows: list[str], failed_rows: list[str], reset_youtube: bool) -> None:
    if reset_youtube:
        acc_base = remove_existing_youtube_log_rows(ACCESSED_LOG)
        fail_base = remove_existing_youtube_log_rows(FAILED_LOG)
    else:
        acc_base = "\n".join(
            line for line in ACCESSED_LOG.read_text(encoding="utf-8").splitlines()
            if "_No sources logged yet_" not in line
        ).rstrip() if ACCESSED_LOG.exists() else ""
        fail_base = "\n".join(
            line for line in FAILED_LOG.read_text(encoding="utf-8").splitlines()
            if "_No failures logged yet_" not in line
        ).rstrip() if FAILED_LOG.exists() else ""

    if accessed_rows:
        ACCESSED_LOG.write_text(acc_base + "\n" + "\n".join(accessed_rows) + "\n", encoding="utf-8")
    if failed_rows:
        FAILED_LOG.write_text(fail_base + "\n" + "\n".join(failed_rows) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch verified urology YouTube transcripts.")
    parser.add_argument("--limit", type=int, default=20, help="Maximum number of transcripts to save.")
    parser.add_argument("--months", type=int, default=12, help="Lookback window in months.")
    parser.add_argument("--delay", type=float, default=3.0, help="Delay in seconds between videos to avoid rate limiting.")
    parser.add_argument("--max-bot-errors", type=int, default=3, help="Stop early if YouTube returns anti-bot verification errors.")
    parser.add_argument("--clean", action="store_true", help="Clear prior transcript JSON files and prior YouTube log rows.")
    args = parser.parse_args()

    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    if args.clean:
        for f in TRANSCRIPTS_DIR.glob("*.json"):
            f.unlink()

    today = dt.datetime.now(dt.timezone.utc).date()
    cutoff_date = today - dt.timedelta(days=int(args.months * 30.4375))
    cutoff_str = cutoff_date.strftime("%Y%m%d")

    print(f"Checking {len(CANDIDATE_VIDEOS)} curated candidates (cutoff >= {cutoff_date.isoformat()}, target={args.limit})")

    saved_count = 0
    consecutive_bot_errors = 0
    accessed_rows: list[str] = []
    failed_rows: list[str] = []
    timestamp = utc_now_str()
    seen_titles: set[str] = set()

    for video_id, category in CANDIDATE_VIDEOS:
        url = f"https://www.youtube.com/watch?v={video_id}"
        if saved_count >= args.limit:
            break
        if args.max_bot_errors and consecutive_bot_errors >= args.max_bot_errors:
            print(f"[STOP] Hit {consecutive_bot_errors} consecutive anti-bot verification errors; stopping without retrying.")
            failed_rows.append(
                f"| {timestamp} | YouTube Video | {md_escape(video_id)} ({md_escape(category)}) | {url} | Skipped after anti-bot gate triggered on prior requests | Run from a residential IP / Codespace or YouTube Data API |"
            )
            continue

        try:
            meta = fetch_video_metadata(video_id)
            consecutive_bot_errors = 0
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc).splitlines()[0]}"
            print(f"[FAIL meta] {video_id} -> {err}")
            if "not a bot" in err.lower() or "requestblocked" in err.lower():
                consecutive_bot_errors += 1
            failed_rows.append(
                f"| {timestamp} | YouTube Video | {md_escape(video_id)} ({md_escape(category)}) | {url} | {md_escape(err)} | Blocked/age-gated/unavailable; do not fabricate |"
            )
            time.sleep(args.delay)
            continue

        title = str(meta.get("title") or "").strip()
        channel = str(meta.get("channel") or meta.get("uploader") or "unknown").strip()
        channel_url = str(meta.get("channel_url") or meta.get("uploader_url") or "").strip()
        raw_date = str(meta.get("upload_date") or "").strip()
        publish_date = format_upload_date(raw_date)
        duration = int(meta.get("duration") or 0)
        view_count = meta.get("view_count")

        if raw_date and len(raw_date) == 8 and raw_date < cutoff_str:
            print(f"[SKIP old] {video_id} ({publish_date}) {title}")
            continue
        if duration and duration < 90:
            print(f"[SKIP short] {video_id} ({duration}s) {title}")
            continue

        norm_title = " ".join(title.lower().split())
        if norm_title in seen_titles:
            print(f"[SKIP duplicate] {video_id} {title}")
            continue

        try:
            transcript = fetch_transcript(video_id, meta)
        except Exception as exc:
            err = f"{type(exc).__name__}: {str(exc).splitlines()[0]}"
            print(f"[FAIL transcript] {video_id} ({title}) -> {err}")
            failed_rows.append(
                f"| {timestamp} | YouTube Transcript | {md_escape(title)} ({md_escape(channel)}) | {url} | {md_escape(err)} | No transcript available; do not summarize |"
            )
            continue

        record = {
            "video_id": video_id,
            "title": title,
            "channel": channel,
            "channel_url": channel_url,
            "authority_tier": authority_score(channel),
            "publish_date": publish_date,
            "url": url,
            "duration_seconds": duration,
            "view_count": view_count,
            "category": category,
            "language": transcript["language"],
            "language_code": transcript["language_code"],
            "is_generated": transcript["is_generated"],
            "snippet_count": transcript["snippet_count"],
            "source_method": transcript["source_method"],
            "fetched_at_utc": timestamp,
            "full_text": transcript["full_text"],
        }

        out_path = TRANSCRIPTS_DIR / f"{video_id}.json"
        out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        seen_titles.add(norm_title)
        saved_count += 1

        rel_path = f"data/youtube_transcripts/{video_id}.json"
        lang_note = (
            f"{transcript['language_code']} ({'auto' if transcript['is_generated'] else 'manual'}, "
            f"{transcript['snippet_count']} snippets via {transcript['source_method']})"
        )
        accessed_rows.append(
            f"| {timestamp} | YouTube Transcript | {md_escape(title)} — {md_escape(channel)} ({publish_date}) | {url} | `{rel_path}` | {md_escape(category)}; {md_escape(lang_note)} |"
        )
        print(f"[SAVED {saved_count:02d}/{args.limit}] {video_id} | {publish_date} | {channel} | {title} ({transcript['snippet_count']} snippets)")
        time.sleep(args.delay)

    write_logs(accessed_rows, failed_rows, reset_youtube=args.clean)
    print(f"\nDone: saved {saved_count} transcripts, logged {len(failed_rows)} failures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
