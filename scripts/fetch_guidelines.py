#!/usr/bin/env python3
"""Fetch publicly accessible 2026 AUA/EAU urology guideline summaries and innovation sources.

- Fetches open PubMed abstracts/metadata via NCBI E-utilities XML API.
- Fetches open trial metadata via ClinicalTrials.gov REST API v2.
- Fetches open HTML guideline pages and clinical articles (EAU, UroToday, Urology Times,
  Targeted Oncology, ImPact Biotech, Yale Medicine, AUA/AUA Journals where accessible).
- Saves clean Markdown summaries into `data/guidelines_and_blogs/`.
- Audits every successful URL in `logs/accessed_sources.md` and every paywalled/blocked/
  failed URL in `logs/failed_sources.md` without fabricating content.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "data" / "guidelines_and_blogs"
ACCESSED_LOG = REPO_ROOT / "logs" / "accessed_sources.md"
FAILED_LOG = REPO_ROOT / "logs" / "failed_sources.md"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

PUBMED_GROUPS: dict[str, dict[str, Any]] = {
    "aua_2026_kidney_ureteral_stones_pubmed.md": {
        "title": "AUA Guideline (2026): Surgical Management of Kidney and Ureteral Stones — PubMed Summaries",
        "pmids": ["41263323", "41263322", "41263325"],
        "topic": "Kidney & Ureteral Stones (AUA 2026)",
    },
    "aua_2026_bph_luts_pubmed.md": {
        "title": "AUA Guideline (2026): Management of LUTS Attributed to BPH — PubMed Summaries",
        "pmids": ["42095481", "42095477", "42095468"],
        "topic": "BPH / LUTS (AUA 2026)",
    },
    "aua_2026_advanced_prostate_cancer_pubmed.md": {
        "title": "AUA/SUO Guideline Amendment (2026): Advanced Prostate Cancer — PubMed Summaries",
        "pmids": ["42462144", "42462145"],
        "topic": "Advanced Prostate Cancer (AUA/SUO 2026)",
    },
    "aua_2026_nmibc_pubmed.md": {
        "title": "AUA/SUO Guideline Update (2026): Non-Muscle Invasive Bladder Cancer (NMIBC) — PubMed Summaries",
        "pmids": ["42689553", "42784640", "41661092"],
        "topic": "NMIBC (AUA/SUO 2026)",
    },
    "innovation_en_bloc_turbt_pubmed.md": {
        "title": "En Bloc Resection of Bladder Tumor (ERBT / NMIBC) — 2025-2026 PubMed Summaries",
        "pmids": ["42492319", "41579322", "41981124", "40926780"],
        "topic": "Innovation (En-Bloc Resection / NMIBC)",
    },
}

CLINICAL_TRIALS: list[dict[str, str]] = [
    {
        "nct_id": "NCT04620239",
        "filename": "trial_enlighted_padeliporfin_vtp.md",
        "topic": "Padeliporfin VTP (ENLIGHTED Phase 3 — LG-UTUC)",
    },
    {
        "nct_id": "NCT05027477",
        "filename": "trial_captain_tulsa.md",
        "topic": "TULSA vs Robotic Prostatectomy (CAPTAIN Trial)",
    },
    {
        "nct_id": "NCT04784507",
        "filename": "trial_en_bloc_turbt.md",
        "topic": "En-Bloc Resection of Bladder Tumors (EBR-BT)",
    },
]

WEB_SOURCES: list[dict[str, str]] = [
    # EAU 2026 Guidelines (Uroweb)
    {
        "filename": "eau_2026_urolithiasis.md",
        "title": "EAU Guidelines on Urolithiasis (2026)",
        "category": "EAU 2026 Guideline",
        "url": "https://uroweb.org/guidelines/urolithiasis",
    },
    {
        "filename": "eau_2026_urolithiasis_changes.md",
        "title": "EAU 2026 Urolithiasis — Summary of Changes",
        "category": "EAU 2026 Guideline",
        "url": "https://uroweb.org/guidelines/urolithiasis/summary-of-changes",
    },
    {
        "filename": "eau_2026_male_luts_bph.md",
        "title": "EAU Guidelines on Management of Non-neurogenic Male LUTS (2026)",
        "category": "EAU 2026 Guideline",
        "url": "https://uroweb.org/guidelines/management-of-non-neurogenic-male-luts",
    },
    {
        "filename": "eau_2026_prostate_cancer.md",
        "title": "EAU Guidelines on Prostate Cancer (2026)",
        "category": "EAU 2026 Guideline",
        "url": "https://uroweb.org/guidelines/prostate-cancer",
    },
    {
        "filename": "eau_2026_nmibc.md",
        "title": "EAU Guidelines on Non-muscle-invasive Bladder Cancer (2026)",
        "category": "EAU 2026 Guideline",
        "url": "https://uroweb.org/guidelines/non-muscle-invasive-bladder-cancer",
    },
    # Direct AUA / Journal of Urology portals (attempted and honestly logged if blocked/paywalled)
    {
        "filename": "aua_2026_stones_portal.md",
        "title": "AUA Surgical Management of Kidney and Ureteral Stones (2026) Portal",
        "category": "AUA 2026 Guideline Portal",
        "url": "https://www.auanet.org/guidelines-and-quality/guidelines/surgical-management-of-kidney-and-ureteral-stones",
    },
    {
        "filename": "aua_2026_bph_portal.md",
        "title": "AUA BPH/LUTS Guideline (2026) Portal",
        "category": "AUA 2026 Guideline Portal",
        "url": "https://www.auanet.org/guidelines-and-quality/guidelines/bph-guideline",
    },
    {
        "filename": "aua_2026_apc_portal.md",
        "title": "AUA/SUO Advanced Prostate Cancer Guideline (2026) Portal",
        "category": "AUA 2026 Guideline Portal",
        "url": "https://www.auanet.org/guidelines-and-quality/guidelines/advanced-prostate-cancer",
    },
    {
        "filename": "aua_2026_nmibc_portal.md",
        "title": "AUA/SUO NMIBC Guideline (2026) Portal",
        "category": "AUA 2026 Guideline Portal",
        "url": "https://www.auanet.org/guidelines-and-quality/guidelines/non-muscle-invasive-bladder-cancer",
    },
    {
        "filename": "auanews_2026_bph_roadmap.md",
        "title": "AUA News: Road Map to the AUA 2026 BPH Management Guideline",
        "category": "Guideline Commentary",
        "url": "https://auanews.net/issues/articles/2026/october-2026/road-map-to-the-aua-2026-benign-prostatic-hyperplasia-management-guideline",
    },
    {
        "filename": "auajournals_2026_stones_fulltext.md",
        "title": "Journal of Urology: Surgical Management of Kidney and Ureteral Stones (2026)",
        "category": "Journal Article",
        "url": "https://www.auajournals.org/doi/full/10.1097/JU.0000000000004844",
    },
    # Emerging innovations (Break Wave, Padeliporfin VTP, TULSA, Robotic en-bloc TURBT)
    {
        "filename": "innovation_break_wave_launch_2026.md",
        "title": "Break Wave Launches on US Commercial Market for Noninvasive Kidney Stone Treatment",
        "category": "Innovation (Break Wave Lithotripsy)",
        "url": "https://www.urologytimes.com/view/break-wave-launches-on-us-commercial-market-for-noninvasive-kidney-stone-treatment",
    },
    {
        "filename": "innovation_break_wave_sound_wcet_2026.md",
        "title": "WCET 2026: Break Wave Lithotripsy Results from the SOUND Pivotal Trial",
        "category": "Innovation (Break Wave Lithotripsy)",
        "url": "https://www.urotoday.com/conference-highlights/wcet-2026/173980-wcet-2026-mp06-04-break-wave-lithotripsy-results-from-the-sound-pivotal-trial-fda-cleared-anesthesia-free-point-of-care-stone-treatment.html",
    },
    {
        "filename": "innovation_padeliporfin_vtp_suo_2026.md",
        "title": "Padeliporfin VTP Demonstrates 71% CR Rate in Low-Grade UTUC (ENLIGHTED)",
        "category": "Innovation (Padeliporfin VTP)",
        "url": "https://www.urologytimes.com/view/padeliporfin-vtp-demonstrates-71-complete-response-rate-low-grade-utuc",
    },
    {
        "filename": "innovation_padeliporfin_targetedonc_2026.md",
        "title": "Targeted Oncology: Padeliporfin VTP Yields 71% CR Rate in Phase 3 UTUC Trial",
        "category": "Innovation (Padeliporfin VTP)",
        "url": "https://www.targetedonc.com/view/padeliporfin-vtp-yields-71-cr-rate-in-phase-3-utuc-trial",
    },
    {
        "filename": "innovation_padeliporfin_impactbiotech_2026.md",
        "title": "ImPact Biotech: Updated ENLIGHTED Trial Data at SUO 2026",
        "category": "Innovation (Padeliporfin VTP)",
        "url": "https://impactbiotech.com/impact-biotech-presents-updated-data-from-phase-3-enlighted-trial-of-padeliporfin-vtp-in-lg-utuc-at-suo-2026/",
    },
    {
        "filename": "innovation_tulsa_captain_urotoday_2026.md",
        "title": "EAU 2026: CAPTAIN Trial — MRI-Guided TULSA vs Robotic Prostatectomy",
        "category": "Innovation (TULSA)",
        "url": "https://www.urotoday.com/conference-highlights/eau-2026/eau-2026-prostate-cancer/167379-eau-2026-captain-randomized-controlled-trial-evaluating-mri-guided-tulsa-versus-robotic-prostatectomy-initial-perioperative-outcomes.html",
    },
    {
        "filename": "innovation_tulsa_captain_dec_2026.md",
        "title": "Urology Times: TULSA Shows Functional Benefits Over Prostatectomy in CAPTAIN Trial",
        "category": "Innovation (TULSA)",
        "url": "https://www.urologytimes.com/view/tulsa-shows-functional-benefits-over-prostatectomy-in-captain-trial",
    },
    {
        "filename": "innovation_tulsa_yale_2026.md",
        "title": "Yale Medicine: TULSA vs. Surgery Prostate Cancer Trial Early Results",
        "category": "Innovation (TULSA)",
        "url": "https://medicine.yale.edu/news-article/tulsa-vs-surgery-prostate-cancer-trial-shows-early-positive-results/",
    },
    {
        "filename": "innovation_robotic_en_bloc_turbt_aua_2026.md",
        "title": "AUA 2026: Transurethral Robotic En-Bloc TURBT — Challenging the Status Quo",
        "category": "Innovation (Robotic En-Bloc Resection)",
        "url": "https://www.urotoday.com/conference-highlights/aua-2026/aua-2026-bladder-cancer/168986-aua-2026-transurethral-robotic-en-bloc-turbt-challenging-status-quo.html",
    },
    {
        "filename": "innovation_holmium_en_bloc_turbt_eau_2026.md",
        "title": "EAU 2026: Holmium Laser En-Bloc Resection vs Conventional TURBT for Large NMIBC",
        "category": "Innovation (En-Bloc Resection)",
        "url": "https://www.urotoday.com/conference-highlights/eau-2026/eau-2026-bladder-cancer/167381-eau-2026-holmium-laser-en-bloc-resection-versus-conventional-turbt-for-large-nmibc-safety-and-mid-term-oncological-outcomes-from-a-prospective-randomized-trial.html",
    },
    {
        "filename": "innovation_break_wave_fda_k252913.md",
        "title": "FDA 510(k) K252913: SonoMotion Break Wave Extracorporeal Lithotripter (Jan 2026)",
        "category": "Innovation (Break Wave Lithotripsy)",
        "url": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K252913",
    },
    {
        "filename": "innovation_break_wave_fda_k261086.md",
        "title": "FDA 510(k) K261086: Next-Gen Break Wave Lithotripter (Apr 2026)",
        "category": "Innovation (Break Wave Lithotripsy)",
        "url": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K261086",
    },
    {
        "filename": "innovation_break_wave_biospace_may2026.md",
        "title": "BioSpace: SonoMotion Break Wave Meets Pivotal Trial Primary Endpoints (May 2026)",
        "category": "Innovation (Break Wave Lithotripsy)",
        "url": "https://www.biospace.com/press-releases/sonomotion-break-wave-lithotripsy-device-meets-pivotal-trial-primary-endpoints",
    },
    {
        "filename": "innovation_tulsa_captain_sir_2026.md",
        "title": "SIR 2026: CAPTAIN Trial Faster Recovery With TULSA vs Robotic Prostatectomy",
        "category": "Innovation (TULSA)",
        "url": "https://www.sirweb.org/for-press/new-study-shows-faster-recovery-with-minimally-invasive-prostate-cancer-treatment/",
    },
]


def utc_now_str() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def md_escape(value: str) -> str:
    return " ".join(str(value or "").replace("|", "\\|").splitlines()).strip()


def clean_html_to_text(html: str, max_chars: int = 20000) -> tuple[str, str]:
    soup = BeautifulSoup(html, "lxml")
    page_title = ""
    if soup.title and soup.title.string:
        page_title = " ".join(soup.title.string.split())

    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav", "aside", "form", "iframe"]):
        tag.decompose()

    main = soup.find("article") or soup.find("main") or soup.body or soup
    blocks: list[str] = []
    seen: set[str] = set()
    for el in main.find_all(["h1", "h2", "h3", "p", "li"]):
        text = " ".join(el.get_text(" ", strip=True).split())
        if len(text) < 25 and el.name not in ("h1", "h2", "h3"):
            continue
        if text in seen:
            continue
        seen.add(text)
        if el.name == "h1":
            blocks.append(f"# {text}")
        elif el.name == "h2":
            blocks.append(f"## {text}")
        elif el.name == "h3":
            blocks.append(f"### {text}")
        elif el.name == "li":
            blocks.append(f"- {text}")
        else:
            blocks.append(text)

    combined = "\n\n".join(blocks).strip()
    if len(combined) > max_chars:
        combined = combined[:max_chars].rsplit("\n", 1)[0] + "\n\n_[Truncated to keep repository compact; see source URL for full text]_"
    return page_title, combined


def xml_text(el: ET.Element | None) -> str:
    if el is None:
        return ""
    return " ".join("".join(el.itertext()).split()).strip()


def fetch_pubmed_group(session: requests.Session, filename: str, cfg: dict[str, Any], ts: str) -> tuple[list[str], list[str]]:
    accessed: list[str] = []
    failed: list[str] = []
    pmids = cfg["pmids"]
    api_url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        f"?db=pubmed&id={','.join(pmids)}&retmode=xml"
    )
    try:
        resp = session.get(api_url, timeout=25)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
        for pmid in pmids:
            failed.append(
                f"| {ts} | PubMed Abstract | {md_escape(cfg['topic'])} (PMID {pmid}) | https://pubmed.ncbi.nlm.nih.gov/{pmid}/ | {md_escape(err)} | Retry NCBI E-utilities |"
            )
        return accessed, failed

    articles = root.findall(".//PubmedArticle")
    found_pmids: set[str] = set()
    sections = [
        f"# {cfg['title']}",
        "",
        f"- **Topic:** {cfg['topic']}",
        f"- **Retrieved (UTC):** {ts}",
        "- **Source API:** NCBI Entrez E-utilities (`efetch` XML)",
        "",
    ]

    for art in articles:
        pmid = xml_text(art.find(".//MedlineCitation/PMID"))
        found_pmids.add(pmid)
        title = xml_text(art.find(".//ArticleTitle"))
        journal = xml_text(art.find(".//Journal/Title"))
        pub_year = xml_text(art.find(".//Journal/JournalIssue/PubDate/Year"))
        pub_month = xml_text(art.find(".//Journal/JournalIssue/PubDate/Month"))
        pub_day = xml_text(art.find(".//Journal/JournalIssue/PubDate/Day"))
        medline_date = xml_text(art.find(".//Journal/JournalIssue/PubDate/MedlineDate"))
        pub_date = " ".join(p for p in (pub_year, pub_month, pub_day) if p) or medline_date or "unknown"

        doi = ""
        for aid in art.findall(".//ArticleIdList/ArticleId"):
            if aid.attrib.get("IdType") == "doi":
                doi = xml_text(aid)
                break

        authors = []
        for author in art.findall(".//AuthorList/Author")[:8]:
            last = xml_text(author.find("LastName"))
            fore = xml_text(author.find("ForeName"))
            coll = xml_text(author.find("CollectiveName"))
            if last:
                authors.append(f"{fore} {last}".strip())
            elif coll:
                authors.append(coll)
        author_str = ", ".join(authors)
        if len(art.findall(".//AuthorList/Author")) > 8:
            author_str += ", et al."

        abstract_parts = []
        for ab in art.findall(".//Abstract/AbstractText"):
            label = ab.attrib.get("Label", "").strip()
            txt = xml_text(ab)
            if txt:
                abstract_parts.append(f"**{label}:** {txt}" if label else txt)

        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        sections.extend([
            f"## {title}",
            "",
            f"- **PMID:** {pmid} ({url})",
            f"- **Journal:** {journal} ({pub_date})",
            f"- **DOI:** {doi or 'N/A'}",
            f"- **Authors:** {author_str or 'N/A'}",
            "",
        ])
        if abstract_parts:
            sections.extend(abstract_parts)
            sections.append("")
        else:
            sections.append("_No abstract text provided in PubMed XML._\n")

        accessed.append(
            f"| {ts} | PubMed Abstract | {md_escape(title)} (PMID {pmid}) | {url} | `data/guidelines_and_blogs/{filename}` | {md_escape(cfg['topic'])} |"
        )
        print(f"[SAVED PubMed] PMID {pmid} -> {filename}")

    for pmid in pmids:
        if pmid not in found_pmids:
            failed.append(
                f"| {ts} | PubMed Abstract | {md_escape(cfg['topic'])} (PMID {pmid}) | https://pubmed.ncbi.nlm.nih.gov/{pmid}/ | Not returned in NCBI XML response | Verify PMID |"
            )

    (OUT_DIR / filename).write_text("\n".join(sections).strip() + "\n", encoding="utf-8")
    return accessed, failed


def fetch_clinical_trial(session: requests.Session, item: dict[str, str], ts: str) -> tuple[list[str], list[str]]:
    nct = item["nct_id"]
    filename = item["filename"]
    topic = item["topic"]
    api_url = f"https://clinicaltrials.gov/api/v2/studies/{nct}"
    human_url = f"https://clinicaltrials.gov/study/{nct}"
    try:
        resp = session.get(api_url, timeout=25)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
        print(f"[FAIL trial] {nct} -> {err}")
        return [], [
            f"| {ts} | ClinicalTrials.gov | {md_escape(topic)} ({nct}) | {human_url} | {md_escape(err)} | Retry ClinicalTrials.gov API |"
        ]

    ps = data.get("protocolSection", {})
    ident = ps.get("identificationModule", {})
    status = ps.get("statusModule", {})
    design = ps.get("designModule", {})
    desc = ps.get("descriptionModule", {})
    sponsor = ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name", "N/A")
    conditions = ", ".join(ps.get("conditionsModule", {}).get("conditions", [])) or "N/A"
    brief_title = ident.get("briefTitle", nct)
    official_title = ident.get("officialTitle", "")
    overall_status = status.get("overallStatus", "unknown")
    start_date = status.get("startDateStruct", {}).get("date", "N/A")
    primary_completion = status.get("primaryCompletionDateStruct", {}).get("date", "N/A")
    completion_date = status.get("completionDateStruct", {}).get("date", "N/A")
    last_update = status.get("lastUpdatePostDateStruct", {}).get("date", "N/A")
    phases = ", ".join(design.get("phases", [])) or "N/A"
    enrollment = design.get("enrollmentInfo", {}).get("count", "N/A")
    brief_summary = desc.get("briefSummary", "").strip()

    md = "\n".join([
        f"# {brief_title}",
        "",
        f"- **NCT ID:** {nct}",
        f"- **Study URL:** {human_url}",
        f"- **API URL:** {api_url}",
        f"- **Topic:** {topic}",
        f"- **Lead Sponsor:** {sponsor}",
        f"- **Status:** {overall_status}",
        f"- **Phase:** {phases}",
        f"- **Enrollment:** {enrollment}",
        f"- **Conditions:** {conditions}",
        f"- **Start Date:** {start_date}",
        f"- **Primary Completion Date:** {primary_completion}",
        f"- **Study Completion Date:** {completion_date}",
        f"- **Last Updated on ClinicalTrials.gov:** {last_update}",
        f"- **Retrieved (UTC):** {ts}",
        "",
        "## Official Title",
        "",
        official_title or "_Not specified_",
        "",
        "## Brief Summary",
        "",
        brief_summary or "_Not specified_",
        "",
    ])
    (OUT_DIR / filename).write_text(md, encoding="utf-8")
    print(f"[SAVED Trial] {nct} -> {filename} (status={overall_status}, primary_completion={primary_completion})")
    return [
        f"| {ts} | ClinicalTrials.gov | {md_escape(brief_title)} ({nct}) | {human_url} | `data/guidelines_and_blogs/{filename}` | {md_escape(topic)}; Status: {overall_status}; Primary completion: {primary_completion} |"
    ], []


def fetch_web_source(session: requests.Session, item: dict[str, str], ts: str) -> tuple[list[str], list[str]]:
    url = item["url"]
    filename = item["filename"]
    title = item["title"]
    category = item["category"]
    try:
        resp = session.get(url, headers=HEADERS, timeout=25, allow_redirects=True)
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
        print(f"[FAIL web] {url} -> {err}")
        return [], [
            f"| {ts} | {md_escape(category)} | {md_escape(title)} | {url} | {md_escape(err)} | Network/timeout error; retry or use open mirror |"
        ]

    if resp.status_code != 200:
        reason = f"HTTP {resp.status_code} ({resp.reason or 'non-200 response'})"
        if resp.status_code in (401, 403):
            reason += " — access blocked/paywalled/bot-protected"
        print(f"[FAIL web] {url} -> {reason}")
        return [], [
            f"| {ts} | {md_escape(category)} | {md_escape(title)} | {url} | {md_escape(reason)} | Use open PubMed/EAU mirror or manual browser access |"
        ]

    page_title, text = clean_html_to_text(resp.text)
    if len(text) < 250:
        reason = f"Extracted text too short ({len(text)} chars); page may be JS-rendered, paywalled, or bot-gated"
        print(f"[FAIL web] {url} -> {reason}")
        return [], [
            f"| {ts} | {md_escape(category)} | {md_escape(title)} | {url} | {md_escape(reason)} | Manual browser verification required |"
        ]

    lower_sample = text[:2000].lower()
    if any(k in lower_sample for k in ("just a moment...", "verify you are human", "attention required! | cloudflare")):
        reason = "Anti-bot / challenge page returned instead of article content"
        print(f"[FAIL web] {url} -> {reason}")
        return [], [
            f"| {ts} | {md_escape(category)} | {md_escape(title)} | {url} | {md_escape(reason)} | Blocked by bot protection; do not fabricate |"
        ]

    md = "\n".join([
        f"# {title}",
        "",
        f"- **Category:** {category}",
        f"- **Source URL:** {url}",
        f"- **Page Title:** {page_title or title}",
        f"- **HTTP Status:** {resp.status_code}",
        f"- **Retrieved (UTC):** {ts}",
        "",
        "---",
        "",
        text,
        "",
    ])
    (OUT_DIR / filename).write_text(md, encoding="utf-8")
    print(f"[SAVED web] {url} -> {filename} ({len(text)} chars)")
    return [
        f"| {ts} | {md_escape(category)} | {md_escape(title)} | {url} | `data/guidelines_and_blogs/{filename}` | HTTP 200; {len(text)} chars extracted |"
    ], []


def append_log_entries(accessed_rows: list[str], failed_rows: list[str]) -> None:
    if accessed_rows:
        existing = ACCESSED_LOG.read_text(encoding="utf-8") if ACCESSED_LOG.exists() else ""
        cleaned = "\n".join(
            line for line in existing.splitlines() if "_No sources logged yet_" not in line
        ).rstrip()
        ACCESSED_LOG.write_text(cleaned + "\n" + "\n".join(accessed_rows) + "\n", encoding="utf-8")

    if failed_rows:
        existing = FAILED_LOG.read_text(encoding="utf-8") if FAILED_LOG.exists() else ""
        cleaned = "\n".join(
            line for line in existing.splitlines() if "_No failures logged yet_" not in line
        ).rstrip()
        FAILED_LOG.write_text(cleaned + "\n" + "\n".join(failed_rows) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch verified 2026 urology guidelines and innovation sources.")
    parser.add_argument("--clean", action="store_true", help="Replace previous non-YouTube guideline/trial log rows.")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ts = utc_now_str()
    session = requests.Session()

    all_accessed: list[str] = []
    all_failed: list[str] = []

    print("=== Fetching 2026 AUA Guideline & ERBT PubMed XML summaries ===")
    for idx, (filename, cfg) in enumerate(PUBMED_GROUPS.items()):
        if idx > 0:
            time.sleep(1.2)
        acc, fail = fetch_pubmed_group(session, filename, cfg, ts)
        all_accessed.extend(acc)
        all_failed.extend(fail)

    print("\n=== Fetching ClinicalTrials.gov v2 API trial records ===")
    for item in CLINICAL_TRIALS:
        time.sleep(0.3)
        acc, fail = fetch_clinical_trial(session, item, ts)
        all_accessed.extend(acc)
        all_failed.extend(fail)

    print("\n=== Fetching public guideline & innovation web pages ===")
    for item in WEB_SOURCES:
        time.sleep(0.3)
        acc, fail = fetch_web_source(session, item, ts)
        all_accessed.extend(acc)
        all_failed.extend(fail)

    if args.clean:
        for path in (ACCESSED_LOG, FAILED_LOG):
            if path.exists():
                kept = [
                    line for line in path.read_text(encoding="utf-8").splitlines()
                    if (
                        line.startswith("#")
                        or line.startswith("| Date")
                        or line.startswith("| ---")
                        or line.strip() == ""
                        or line.startswith("Audit log")
                        or "| YouTube Transcript |" in line
                        or "| YouTube Video |" in line
                    )
                ]
                path.write_text("\n".join(kept).rstrip() + "\n", encoding="utf-8")

    append_log_entries(all_accessed, all_failed)
    print(f"\nDone: {len(all_accessed)} source entries accessed, {len(all_failed)} failed/blocked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
