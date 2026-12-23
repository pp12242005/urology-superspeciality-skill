# urology-superspeciality-skill

[![Launch Urology Clinical Decision Support](https://img.shields.io/badge/Launch%20Urology%20Clinical%20Decision%20Support-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://urology-clinical-support.streamlit.app/)

**Live App:** [https://urology-clinical-support.streamlit.app/](https://urology-clinical-support.streamlit.app/)

> **Note:** AI clinical decision support for informational/educational use only — a qualified urologist makes all final decisions. Do **not** enter patient names or any identifying information (**zero PHI**).

A structured repository and AI agent skill scaffold for curating urology superspeciality knowledge, guidelines, blogs, YouTube transcripts, and upcoming innovations.

## Repository Structure

```text
urology-superspeciality-skill/
├── README.md
├── SKILL.md
├── data/
│   ├── youtube_transcripts/
│   ├── guidelines_and_blogs/
│   └── innovations_next_6m.md
├── scripts/
└── logs/
    ├── accessed_sources.md
    └── failed_sources.md
```

- `SKILL.md` — Skill metadata, scope, directory map, and workflow instructions.
- `data/youtube_transcripts/` — Extracted transcripts and summaries from urology educational videos and lectures.
- `data/guidelines_and_blogs/` — Saved guideline notes, clinical updates, and blog summaries.
- `data/innovations_next_6m.md` — Rolling 6-month tracker of emerging devices, trials, guidelines, and techniques.
- `scripts/` — Helper scripts for fetching, parsing, indexing, or validating sources.
- `logs/accessed_sources.md` — Audit log of successfully retrieved sources.
- `logs/failed_sources.md` — Audit log of sources that could not be accessed (with error details and follow-up actions).

## Ephemeral Workflow

To avoid leaving permanent files on a local machine, work inside a GitHub Codespace or a temporary workspace (such as `/tmp/urology-skill`), push commits to the remote repository, and delete the temporary directory afterward.

## Disclaimer

This repository is an educational and research knowledge scaffold. Always verify clinical decisions against current primary guidelines and institutional protocols.
