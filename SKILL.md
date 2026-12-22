---
name: urology-superspeciality-skill
description: Structured urology superspeciality knowledge base covering guidelines, clinical blogs, YouTube transcripts, and a rolling 6-month innovation tracker with full source auditing.
---

# Urology Superspeciality Skill

## Overview

This skill organizes curated urology superspeciality reference material to support literature review, guideline lookup, teaching, and emerging-technology tracking.

## Directory Map

- `data/youtube_transcripts/` — Cleaned transcripts and structured notes from vetted urology videos, conferences, and surgical walkthroughs.
- `data/guidelines_and_blogs/` — Summarized clinical guidelines, society updates, and specialist blog posts.
- `data/innovations_next_6m.md` — Forward-looking tracker of expected trials, approvals, devices, and guideline updates over the next 6 months.
- `scripts/` — Automation scripts for ingestion, formatting, and validation.
- `logs/accessed_sources.md` — Record of every source successfully retrieved and ingested.
- `logs/failed_sources.md` — Record of every source that failed retrieval (paywall, blocked, missing transcript, broken URL, etc.).

## Subspecialty Domains

- Uro-oncology
- Endourology and Stone Disease
- Reconstructive Urology
- Pediatric Urology
- Female Urology, Pelvis, and Neurourology
- Andrology and Men's Health
- Renal Transplantation

## Workflow

1. **Ingest**: Save verified transcripts under `data/youtube_transcripts/` and guideline/blog summaries under `data/guidelines_and_blogs/`.
2. **Track Innovations**: Add upcoming milestones and emerging evidence to `data/innovations_next_6m.md`.
3. **Audit**: Log every attempted retrieval in `logs/accessed_sources.md` (on success) or `logs/failed_sources.md` (on failure). Do not fabricate or infer unverified source content.
4. **Sync**: Commit and push updates to GitHub from an ephemeral workspace and remove temporary local copies when finished.

## Clinical Safety

Materials collected here are for educational and research reference only and do not substitute for primary clinical guidelines, peer-reviewed literature, or individualized clinical judgment.
