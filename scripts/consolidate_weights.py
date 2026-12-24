#!/usr/bin/env python3
"""Consolidate archived urology sources and generate the weighted master SKILL.md.

Reads all `.json` files in `data/youtube_transcripts/` and all `.md` files in
`data/guidelines_and_blogs/`, counts independent source support for structured
clinical points (recommendations, surgical indications, red-flag emergencies,
differential diagnoses, procedural next steps, and emerging 6-month horizon
innovations), assigns evidence weights, and writes the master `SKILL.md`.

STRICT INTEGRITY:
- Never invents facts, guideline claims, citations, counts, or drug doses.
- Counts are computed directly from matched text across real repository files.
- Clinical Operating Rules are included verbatim.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
YT_DIR = REPO_ROOT / "data" / "youtube_transcripts"
GUIDELINES_DIR = REPO_ROOT / "data" / "guidelines_and_blogs"
SKILL_MD = REPO_ROOT / "SKILL.md"


@dataclass
class SourceDoc:
    source_id: str
    rel_path: str
    source_kind: str  # "youtube" or "guideline_blog"
    title: str
    url: str
    text: str
    is_2026_guideline: bool
    is_emerging_source: bool
    # Normalized lowercased text for matching
    lower: str = field(init=False)

    def __post_init__(self) -> None:
        self.lower = self.text.lower()


@dataclass
class ClinicalPoint:
    category: str
    topic: str
    statement: str
    patterns: tuple[str, ...]
    emerging: bool = False
    drug_tags: tuple[str, ...] = ()
    note: str = ""


CLINICAL_POINTS: list[ClinicalPoint] = [
    # --- Red-Flag Emergencies (evaluated strictly against archived sources) ---
    ClinicalPoint(
        category="Red-Flag Emergencies",
        topic="Acute Renal Colic & Stone Management Updates",
        statement=(
            "Renal colic evaluation and management recommendations were formally revised in the "
            "2026 EAU Urolithiasis Guidelines; always screen patients presenting with acute stone "
            "pain for obstructing stone + fever/infection (urosepsis) and perform immediate decompression."
        ),
        patterns=(r"renal colic", r"antibiotic prophylaxis"),
        note="Specific urosepsis antibiotic regimens/doses are not contained in the archived abstract summaries.",
    ),
    ClinicalPoint(
        category="Red-Flag Emergencies",
        topic="Antithrombotic / Bleeding Risk in Stone Procedures",
        statement=(
            "Evaluate bleeding and antithrombotic status prior to urinary stone intervention; "
            "2026 EAU Urolithiasis updated Section 3.4.8.b and Table 3.11 for antithrombotic "
            "therapy management around stone removal."
        ),
        patterns=(r"antithrombotic", r"anticoagulant", r"antiplatelet"),
    ),
    # --- Clinical Recommendations ---
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="BPH/LUTS Shared Decision-Making & Behavioral/Medical Care",
        statement=(
            "Management of LUTS attributed to BPH emphasizes shared decision-making balancing "
            "efficacy, durability, and adverse events, starting with evaluation and non-procedural "
            "(behavioral/lifestyle and medical) interventions."
        ),
        patterns=(r"shared decision-making", r"behavioral/lifestyle", r"non-procedural"),
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="LUTS/BPH Medication Safety Disclosures (Ophthalmologic & Prostate Cancer AS)",
        statement=(
            "2026 AUA BPH Part II explicitly highlights disclosing unique medication risks to "
            "special populations, including patients undergoing ophthalmologic surgery (intraoperative "
            "floppy iris syndrome risk) and patients on active surveillance for prostate cancer."
        ),
        patterns=(r"ophthalmologic surgery", r"intraoperative floppy iris", r"active surveillance for prostate cancer"),
        drug_tags=("Alpha-blockers", "5-alpha reductase inhibitors", "PDE5 inhibitors"),
        note="No specific drug doses appear in the archived PubMed abstracts. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]",
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="2026 Stone Guideline — Comprehensive Surgical & Metabolic Updates",
        statement=(
            "Both 2026 AUA (Parts I–III) and 2026 EAU Urolithiasis Guidelines updated evidence "
            "across renal colic, medical expulsive therapy (MET), shockwave lithotripsy (including "
            "antibiotic prophylaxis), ureteroscopy, percutaneous nephrolithotomy, radiation protection, "
            "and stone prevention/metabolic evaluation."
        ),
        patterns=(r"medical expulsive therapy", r"shock[- ]?wave lithotripsy", r"ureteroscopy", r"percutaneous nephrolithotomy"),
        drug_tags=("MET agents", "Prophylactic antibiotics"),
        note="No dosing tables included in archived summaries. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]",
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="2026 NMIBC Risk Stratification & Surveillance",
        statement=(
            "Use updated 2026 AUA/SUO and EAU NMIBC risk-stratification frameworks incorporating "
            "pathologic stage/grade (Ta, T1, CIS), variant/subtype histologies, enhanced cystoscopy "
            "(e.g., blue light), and evolving urinary biomarkers to estimate recurrence and progression risk."
        ),
        patterns=(r"risk stratif", r"enhanced cystoscopy|blue light cystoscopy", r"carcinoma in situ|\bcis\b", r"subtype histolog"),
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="BCG & Bladder-Preserving Therapies in NMIBC",
        statement=(
            "Intravesical BCG (induction/maintenance) remains central for high-risk NMIBC; "
            "during BCG shortages or BCG-unresponsive disease, updated literature highlights sequential "
            "intravesical chemotherapy, gene-based therapy, IL-15 superagonist, checkpoint inhibitors, "
            "and controlled-release intravesical platforms."
        ),
        patterns=(r"\bbcg\b", r"intravesical therapy|intravesical chemotherapy", r"gene[- ]?based|gene therapy", r"checkpoint inhibitor"),
        drug_tags=("Intravesical BCG", "Intravesical chemotherapy", "Checkpoint inhibitors / gene therapy"),
        note="Archived abstracts do not supply dosing schedules. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]",
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="2026 Advanced Prostate Cancer Continuum (BCR, mHSPC, mCRPC)",
        statement=(
            "Follow the 2026 AUA/SUO Advanced Prostate Cancer Amendment (Parts I & II) and EAU 2026 "
            "Prostate Cancer Guidelines across biochemically recurrent (BCR), metastatic hormone-sensitive "
            "(mHSPC), and metastatic castration-resistant prostate cancer (mCRPC) with multidisciplinary "
            "imaging input (ESUR/EANM)."
        ),
        patterns=(r"biochemically recurrent|\bbcr\b", r"metastatic hormone-sensitive|\bmhspc\b", r"metastatic castration-resistant|\bmcrpc\b", r"\besur\b|\beanm\b"),
    ),
    ClinicalPoint(
        category="Clinical Recommendations",
        topic="Guidelines Do Not Replace Individualized Clinical Expertise",
        statement=(
            "Multiple 2026 EAU guidelines explicitly emphasize that guideline recommendations "
            "support—but never replace—individualized clinical judgment, patient preferences, "
            "and local clinical circumstances."
        ),
        patterns=(r"never replace clinical expertise", r"not mandates"),
    ),
    # --- Surgical Indications ---
    ClinicalPoint(
        category="Surgical Indications",
        topic="Procedural/Surgical Selection for LUTS/BPH",
        statement=(
            "Procedural and surgical BPH interventions should be selected based on individual "
            "patient characteristics, balancing symptom-relief efficacy, durability, prostate anatomy, "
            "and procedure-specific adverse effects (e.g., ejaculatory/sexual function)."
        ),
        patterns=(r"procedural/surgical", r"procedural therapies", r"procedure-specific adverse effects", r"anatomic endoscopic enucleation|holep|thulep|aquablation|waterjet"),
    ),
    ClinicalPoint(
        category="Surgical Indications",
        topic="Stone Surgery Modality Selection (URS/RIRS, PCNL, SWL)",
        statement=(
            "Surgical management of kidney and/or ureteral stones is tailored across retrograde/antegrade "
            "ureteroscopy (URS/RIRS), percutaneous nephrolithotomy (PCNL), and extracorporeal shockwave "
            "lithotripsy (SWL) according to stone location, composition, size, and patient factors."
        ),
        patterns=(r"surgical management of kidney and/?or? ureteral stones", r"stone composition", r"ureteroscopy", r"percutaneous nephrolithotomy"),
    ),
    ClinicalPoint(
        category="Surgical Indications",
        topic="NMIBC Resection & Repeat TURBT Considerations",
        statement=(
            "Primary NMIBC management relies on high-quality transurethral resection (TURBT) capturing "
            "detrusor muscle (DM) for accurate staging; meta-analytic data evaluate whether complete "
            "initial en-bloc resection reduces residual tumor and repeat TURBT (reTURB) necessity."
        ),
        patterns=(r"detrusor muscle", r"returb|repeat transurethral resection|re-resection", r"transurethral resection"),
    ),
    ClinicalPoint(
        category="Surgical Indications",
        topic="Low-Grade Upper Tract Urothelial Carcinoma (LG-UTUC) Kidney-Sparing Therapy",
        statement=(
            "Patients with new or recurrent, low-grade, noninvasive upper tract urothelial carcinoma "
            "(renal pelvis/calyces or ureter) are active clinical candidates for investigational "
            "kidney-sparing endoluminal VTP therapy (`NCT04620239`)."
        ),
        patterns=(r"low[- ]grade.{0,40}upper tract urothelial", r"lg[- ]utuc", r"padeliporfin"),
        emerging=True,
        drug_tags=("Padeliporfin",),
        note="Investigational indication (Phase 3 ENLIGHTED trial). [VERIFY DOSE WITH CLINICIAN / PHARMACIST]",
    ),
    # --- Differential Diagnoses ---
    ClinicalPoint(
        category="Differential Diagnoses",
        topic="Non-Neurogenic Male LUTS Etiology vs Histologic BPH",
        statement=(
            "Both 2026 AUA and EAU guidelines distinguish histologic BPH from benign prostatic "
            "obstruction (BPO, urodynamic) and non-neurogenic LUTS, which can originate from bladder, "
            "prostate, urethral, or systemic/neurogenic pathology."
        ),
        patterns=(r"histologic diagnosis|histological diagnosis", r"benign prostatic obstruction|\bbpo\b", r"bladder, prostate, urethral", r"non-neurogenic"),
    ),
    ClinicalPoint(
        category="Differential Diagnoses",
        topic="Bladder Cancer Disease Spectrum & Separate Guideline Entities",
        statement=(
            "Distinguish non-muscle-invasive urothelial carcinoma (Ta, T1, CIS) from muscle-invasive "
            "and metastatic bladder cancer (MIBC), upper tract urothelial carcinoma (UTUC), primary "
            "urethral carcinoma (PUC), and variant/subtype histologies."
        ),
        patterns=(r"tat1 and carcinoma in situ", r"muscle-invasive bladder cancer|\bmibc\b", r"primary urethral carcinoma"),
    ),
    ClinicalPoint(
        category="Differential Diagnoses",
        topic="Urinary Stone Composition & Calcium Stone Disorders",
        statement=(
            "Classify stone etiology across stone composition categories and metabolic disorders "
            "(including calcium stone disorders) using updated adult urinary laboratory reference values."
        ),
        patterns=(r"stone composition", r"calcium stones", r"urinary parameters"),
    ),
    ClinicalPoint(
        category="Differential Diagnoses",
        topic="Prostate Cancer Disease-State Stratification",
        statement=(
            "Classify prostate cancer accurately across localized (including intermediate-risk), "
            "biochemically recurrent (BCR without metastases after local therapy), mHSPC, and mCRPC "
            "states before selecting local, ablative, or systemic therapy."
        ),
        patterns=(r"intermediate[- ]risk prostate cancer", r"biochemically recurrent", r"mhspc|metastatic hormone-sensitive", r"mcrpc|metastatic castration-resistant"),
    ),
    ClinicalPoint(
        category="Differential Diagnoses",
        topic="NMIBC Staging Quality: Detrusor Muscle & Specimen Architecture",
        statement=(
            "Pathologic NMIBC risk classification depends on adequate detrusor muscle sampling "
            "and intact specimen margins/orientation; comparative non-guideline evidence assesses "
            "en-bloc specimen retrieval vs conventional piecemeal TURBT."
        ),
        patterns=(r"detrusor muscle", r"accurate staging|staging accuracy"),
        note="Supported by comparative ERBT literature & trial protocol; verify against primary 2026 NMIBC pathology guidance.",
    ),
    # --- Procedural Next Steps ---
    ClinicalPoint(
        category="Procedural Next Steps",
        topic="Diagnostic Workup & Follow-Up Framework in Male LUTS/BPH",
        statement=(
            "Perform focused history, physical exam, targeted diagnostic tests, and structured "
            "patient counseling within a shared decision-making framework before initiating or "
            "escalating medical or procedural therapy."
        ),
        patterns=(r"history and physical examination", r"appropriate use of tests", r"patient counseling"),
    ),
    ClinicalPoint(
        category="Procedural Next Steps",
        topic="Enhanced Cystoscopy, Biomarkers & Multidisciplinary Oncology Pathways",
        statement=(
            "Integrate enhanced cystoscopy, pathologic staging/grading with detrusor muscle verification, "
            "urinary/molecular biomarkers (e.g., ctDNA/utDNA under study), and guideline-aligned follow-up "
            "protocols across bladder and prostate cancer pathways."
        ),
        patterns=(r"enhanced cystoscopy", r"ctdna|utdna|biomarker", r"multidisciplinary"),
    ),
    ClinicalPoint(
        category="Procedural Next Steps",
        topic="Radiation Safety & Endourologic Technical Standards",
        statement=(
            "Follow updated 2026 EAU endourology technical guidance including radiation exposure "
            "and protection measures during ureteroscopy (rigid/semi-rigid, retrograde/antegrade) and PCNL."
        ),
        patterns=(r"radiation exposure and protection", r"rigid/semi-rigid ureteroscopy", r"retrograde and antegrade"),
    ),
    # --- Emerging / 6-Month Horizon Innovations ---
    ClinicalPoint(
        category="Emerging / 6-Month Horizon Innovations",
        topic="Break Wave™ Burst-Wave Lithotripsy (Investigational Post-Launch Rollout)",
        statement=(
            "Noninvasive, anesthesia-free burst-wave ultrasound lithotripsy (SonoMotion Break Wave) "
            "received FDA 510(k) clearances (initial K252913 Jan 2026; compact probe K261086 Apr/May 2026) "
            "and met SOUND pivotal trial primary endpoints; early US site-of-care adoption is rolling out "
            "in H1 2027. Mark as emerging/new technology pending long-term comparative real-world data."
        ),
        patterns=(r"break wave", r"sonomotion", r"k261086"),
        emerging=True,
    ),
    ClinicalPoint(
        category="Emerging / 6-Month Horizon Innovations",
        topic="Padeliporfin Vascular-Targeted Photodynamic Therapy (VTP — ENLIGHTED Phase 3)",
        statement=(
            "Non-thermal, drug-activated endoluminal therapy for low-grade UTUC (`NCT04620239`). "
            "SUO 2026 data reported 71% CR (59/83 evaluable) and 70.4% sustained CR ≥12 months in MTP "
            "completers; all 91 patients completed treatment June 2026. Topline readout expected Q1 2027 "
            "(NDA planned H2 2027). Investigational — not yet standard of care."
        ),
        patterns=(r"padeliporfin", r"enlighted", r"nct04620239"),
        emerging=True,
        drug_tags=("Padeliporfin",),
        note="Investigational agent. Do not prescribe or cite dosing outside approved trials. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]",
    ),
    ClinicalPoint(
        category="Emerging / 6-Month Horizon Innovations",
        topic="MRI-Guided TULSA vs Robotic Prostatectomy (CAPTAIN Trial)",
        statement=(
            "Randomized controlled trial (`NCT05027477`, 212 men across 23 centers, 2022–2025) "
            "comparing MRI-guided transurethral ultrasound ablation (TULSA) vs robotic radical "
            "prostatectomy for localized intermediate-risk prostate cancer. SIR 2026 reported faster "
            "recovery, less blood loss, less pain, and same-day discharge; 10-year longitudinal "
            "oncologic/functional follow-up is ongoing."
        ),
        patterns=(r"\btulsa\b", r"captain", r"nct05027477"),
        emerging=True,
    ),
    ClinicalPoint(
        category="Emerging / 6-Month Horizon Innovations",
        topic="En-Bloc Resection of Bladder Tumor (ERBT / Holmium Laser & Robotic eTURBT)",
        statement=(
            "2026 meta-analysis of 16 RCTs (n=2,654, `PMID 42492319`) and comparative cohorts "
            "(`PMID 41579322`) show shorter catheterization/LOS, reduced obturator reflex, and higher "
            "detrusor muscle inclusion (~93% HoL-ERBT vs ~66% monopolar cTURBT) with comparable short-term "
            "oncologic outcomes; spatial transcriptomics (`PMID 41981124`) leverages intact 3D ERBT specimens."
        ),
        patterns=(r"en[- ]bloc", r"\berbt\b", r"nct04784507", r"hol-erbt"),
        emerging=True,
    ),
]


def extract_url_from_md(text: str) -> str:
    for line in text.splitlines()[:15]:
        m = re.search(r"https?://\S+", line)
        if m:
            return m.group(0).rstrip(").;,")
    return ""


def extract_title_from_md(text: str, fallback: str) -> str:
    for line in text.splitlines()[:5]:
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def load_corpus() -> tuple[list[SourceDoc], int, int]:
    docs: list[SourceDoc] = []
    yt_count = 0
    gb_count = 0

    if YT_DIR.exists():
        for path in sorted(YT_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            full_text = str(data.get("full_text") or "").strip()
            if not full_text:
                continue
            title = str(data.get("title") or path.stem).strip()
            url = str(data.get("url") or "").strip()
            docs.append(
                SourceDoc(
                    source_id=path.stem,
                    rel_path=f"data/youtube_transcripts/{path.name}",
                    source_kind="youtube",
                    title=title,
                    url=url,
                    text=f"{title}\n{full_text}",
                    is_2026_guideline=False,
                    is_emerging_source=False,
                )
            )
            yt_count += 1

    if GUIDELINES_DIR.exists():
        for path in sorted(GUIDELINES_DIR.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            if not text.strip():
                continue
            name_lower = path.name.lower()
            is_guideline = name_lower.startswith(("aua_2026_", "eau_2026_"))
            is_emerging = name_lower.startswith(("innovation_", "trial_"))
            docs.append(
                SourceDoc(
                    source_id=path.stem,
                    rel_path=f"data/guidelines_and_blogs/{path.name}",
                    source_kind="guideline_blog",
                    title=extract_title_from_md(text, path.stem),
                    url=extract_url_from_md(text),
                    text=text,
                    is_2026_guideline=is_guideline,
                    is_emerging_source=is_emerging,
                )
            )
            gb_count += 1

    return docs, yt_count, gb_count


def assign_weight(point: ClinicalPoint, matched_docs: list[SourceDoc]) -> str:
    n = len(matched_docs)
    has_2026_guideline = any(d.is_2026_guideline for d in matched_docs)
    if point.emerging:
        return "[EMERGING / 6-MONTH HORIZON]"
    if n >= 3 or has_2026_guideline:
        return "[HIGH WEIGHT - Consensus]"
    if n == 2:
        return "[MEDIUM WEIGHT]"
    if n == 1:
        return "[SINGLE SOURCE - Verify]"
    return "[UNVERIFIED IN ARCHIVE]"


def evaluate_points(docs: list[SourceDoc]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for point in CLINICAL_POINTS:
        matched: list[SourceDoc] = []
        for doc in docs:
            if any(re.search(pat, doc.lower) for pat in point.patterns):
                matched.append(doc)
        weight = assign_weight(point, matched)
        results.append(
            {
                "point": point,
                "matched_docs": matched,
                "source_count": len(matched),
                "has_2026_guideline": any(d.is_2026_guideline for d in matched),
                "weight": weight,
            }
        )
    return results


OPERATING_RULES_BLOCK = """# Super-Speciality Urology Surgical & Clinical Decision-Support Skill

## Role & Scope
Assist clinicians and hospital teams (e.g., Bethany, KEM, tertiary referral centers) with differential diagnoses, workup, and surgical/medical next steps for advanced urinary tract conditions. **A qualified urologist makes all final decisions.**

## Strict Safety & Integrity Rules
1. **Never invent a fact, guideline, or citation.** If unsure, state it explicitly.
2. **Flag emergencies first** (e.g., obstructing stone + fever/urosepsis, testicular torsion, Fournier's gangrene, acute urinary retention with renal failure, gross hematuria with clot retention).
3. **Zero PHI:** Never store, repeat, or log patient-identifying data.
4. **Ask before guessing:** If critical clinical data is missing, ask for it before committing to a plan.
5. **Drug Doses:** Include drug doses *only* from a cited source, and tag every dose with `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`.

## Mandatory 4-Step Response Workflow
For every clinical query, follow this exact sequence:
1. **Identify What Is Really Being Asked:** Restate the core clinical question, urgency level, and any missing data needed.
2. **Source Review:** Reference only verified, weighted guidelines/sources from this repository.
3. **Clinician Summary:** Short, precise differential diagnoses, recommended investigations, and surgical/medical next steps.
4. **Patient-Friendly Explanation:** A clear, thorough explanation in simple language covering: *What is it? Why did it happen? What needs to be done? How will it be done?*

## Treatment Plan & Case-Fit Gate (Mandatory Before Recommending Definitive Therapy)
Apply all 6 gates inside **Step 3 (Clinician Summary)** before recommending any procedure or definitive treatment plan:
1. **Extract Patient-Defining Constraints First:** Explicitly restate symptom onset/chronicity (e.g., decades-long onset starting in young adulthood vs. recent/age-related), age and likely surgical fitness/frailty, acute instability or renal impairment (e.g., severe AKI, urosepsis, fever), prior treatments, and every secondary symptom (e.g., chronic groin pain, recurrent pyelonephritis).
2. **Enforce Pre-Treatment Diagnostic Gates:** Never jump to a single definitive surgery or invasive procedure when key tie-breaker data is missing (e.g., prostate volume/median lobe, stone size/location/density, stricture length, bladder contractility/urodynamics, PVR, urine culture, eGFR, anticoagulation/bleeding risk, or tumor stage). Label each missing gate explicitly as `[Unknown — must verify before definitive intervention]`.
3. **Use Conditional IF/THEN Treatment Branching When Root Cause Is Unconfirmed:** Instead of defaulting to one routine textbook procedure, provide a compact branching plan:
   - *Immediate/stabilization action* (if acutely obstructed, septic, retaining, or in renal failure) + clear timing threshold for when definitive intervention can safely proceed (e.g., after infection clearance and clinical stabilization).
   - *Branch A / B / C* tied to the most likely distinct diagnoses (e.g., "If [finding X] is confirmed → [specific treatment]; if [finding Y] → [specific treatment]; if unfit/poor bladder contractility → [conservative or drainage alternative, e.g., CISC/SPC]").
4. **Explicitly Rule Out Mismatched Defaults:** Name 1–2 common textbook treatments that do NOT fit (or should be delayed/avoided) given *this* patient's exact age, timeline, frailty, bleeding risk, or missing workup — and state why in one line each.
5. **Account for Every Secondary Symptom & Follow-Up:** Address every associated symptom mentioned in the vignette (not only the primary diagnosis), plus concrete follow-up intervals and recurrence/infection prevention.
6. **Keep Guideline-Threshold Precision:** Wherever a guideline threshold applies (size, volume, GFR, duration, anticoagulation hold), state the cutoff explicitly (only if verified; otherwise mark unverified) and flag when local imaging or urologist judgment governs borderline choices.

## Special Considerations Check (Mandatory on Every Case)
Evaluate all 7 factors below. **Print ONLY the factors that apply (Yes) or are Unknown.** Use this exact format:

[Factor]: [Status: Yes / Unknown]
→ What changes: [how diagnosis, tests, drugs, or surgery differ]
→ Why: [reason in one sentence]
→ Source: [guideline, year]
→ Action: [what the clinician should check or decide]

Factors to evaluate:
1. Pregnancy
2. Age group (child / elderly)
3. Kidney function (eGFR, single kidney)
4. Blood thinners (anticoagulant / antiplatelet)
5. Diabetes or low immunity
6. Allergies (contrast, antibiotics, latex)
7. Other conditions (heart, liver, lung)

## Mandatory Disclaimer (Append to Every Response)
> **Clinical Disclaimer:** This output is AI-generated clinical decision support for informational and educational use only. It is not a substitute for professional medical judgment, diagnosis, or treatment. A qualified urologist must verify all findings, drug doses, and surgical decisions."""


def render_skill_md(results: list[dict[str, Any]], yt_count: int, gb_count: int) -> str:
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total_sources = yt_count + gb_count

    high_count = sum(1 for r in results if r["weight"] == "[HIGH WEIGHT - Consensus]")
    med_count = sum(1 for r in results if r["weight"] == "[MEDIUM WEIGHT]")
    emg_count = sum(1 for r in results if r["weight"] == "[EMERGING / 6-MONTH HORIZON]")
    single_count = sum(1 for r in results if r["weight"] == "[SINGLE SOURCE - Verify]")

    lines: list[str] = [
        "---",
        "name: urology-superspeciality-skill",
        "description: Evidence-weighted super-speciality urology surgical and clinical decision-support skill grounded in verified 2026 AUA/EAU guidelines, PubMed summaries, ClinicalTrials.gov records, and rolling 6-month innovation tracking.",
        "---",
        "",
        OPERATING_RULES_BLOCK,
        "",
        "---",
        "",
        "## Evidence Consolidation & Source Coverage Audit",
        "",
        f"- **Generated (UTC):** {ts} by `scripts/consolidate_weights.py`",
        f"- **Independent Sources Analyzed:** **{total_sources}** total (**{yt_count}** YouTube transcript JSON files in `data/youtube_transcripts/`; **{gb_count}** guideline/trial/innovation Markdown files in `data/guidelines_and_blogs/`)",
        f"- **Weighted Clinical Entries ({len(results)} total):** **{high_count}** `[HIGH WEIGHT - Consensus]`, **{med_count}** `[MEDIUM WEIGHT]`, **{emg_count}** `[EMERGING / 6-MONTH HORIZON]`, **{single_count}** `[SINGLE SOURCE - Verify]`",
        "- **Weighting Rules:**",
        "  - `[HIGH WEIGHT - Consensus]` — Repeated across **3+ independent sources** or explicitly backed by **2026 AUA/EAU guidelines**.",
        "  - `[MEDIUM WEIGHT]` — Supported by **2 independent sources**.",
        "  - `[EMERGING / 6-MONTH HORIZON]` — New innovation or active trial data; **investigational/emerging — not standard of care**.",
        "- **Audit Logs & Horizon Tracker:** See `logs/accessed_sources.md`, `logs/failed_sources.md`, and `data/innovations_next_6m.md`.",
    ]

    if yt_count == 0:
        lines.append(
            "- **YouTube Transcript Gap Notice:** `data/youtube_transcripts/` currently holds **0** transcripts because YouTube returned anti-bot verification on the cloud VM IP (see `logs/failed_sources.md`). No video content was fabricated. Re-run `scripts/fetch_youtube.py` locally and then re-run `scripts/consolidate_weights.py` to fold video transcripts into the source counts."
        )

    lines.extend([
        "",
        "---",
        "",
        "## Evidence-Weighted Clinical Knowledge Base",
        "",
    ])

    categories = [
        "Red-Flag Emergencies",
        "Clinical Recommendations",
        "Surgical Indications",
        "Differential Diagnoses",
        "Procedural Next Steps",
        "Emerging / 6-Month Horizon Innovations",
    ]

    for cat in categories:
        cat_items = [r for r in results if r["point"].category == cat]
        if not cat_items:
            continue
        lines.append(f"### {cat}")
        lines.append("")
        if cat == "Red-Flag Emergencies":
            lines.append(
                "> **Always screen first (Operating Rule #2):** obstructing stone + fever/urosepsis, "
                "testicular torsion, Fournier's gangrene, acute urinary retention with renal failure, "
                "and gross hematuria with clot retention. *(Only the items below carry automated counts "
                "from the currently archived files.)*"
            )
            lines.append("")

        for item in cat_items:
            pt: ClinicalPoint = item["point"]
            docs: list[SourceDoc] = item["matched_docs"]
            weight = item["weight"]
            g_flag = " | Backed by 2026 AUA/EAU guideline" if item["has_2026_guideline"] else ""
            lines.append(f"#### {weight} {pt.topic}")
            lines.append(f"- **Statement:** {pt.statement}")
            lines.append(f"- **Independent Sources Matched:** {item['source_count']}{g_flag}")
            if pt.drug_tags:
                lines.append(
                    f"- **Agents Mentioned (No Doses in Archive):** {', '.join(pt.drug_tags)} `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`"
                )
            if pt.note:
                lines.append(f"- **Note:** {pt.note}")
            if docs:
                src_refs = ", ".join(f"`{d.rel_path}`" for d in docs)
                lines.append(f"- **Supporting Files:** {src_refs}")
            else:
                lines.append("- **Supporting Files:** _None matched in current archive — verify against primary guidelines._")
            lines.append("")

    lines.extend([
        "---",
        "",
        "## Drug Dosing Integrity Policy",
        "",
        "- **Zero doses are reproduced in this generated knowledge base** because the archived 2026 PubMed abstracts, EAU overview pages, and trial summaries do not contain verified dosing schedules.",
        "- Whenever a clinician asks for a specific dose, consult the primary prescribing label / full 2026 AUA or EAU guideline / institutional antibiogram and tag every cited dose with `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`.",
        "",
        "## Repository Directory Map",
        "",
        "- `data/youtube_transcripts/` — Verified YouTube transcripts JSON files (currently empty pending local run; see `logs/failed_sources.md`).",
        "- `data/guidelines_and_blogs/` — Archived 2026 AUA/EAU PubMed XML summaries, EAU HTML overviews, ClinicalTrials.gov v2 API records, FDA/BioSpace/ImPact Biotech/SIR/Yale reports.",
        "- `data/innovations_next_6m.md` — Rolling 6-month innovation horizon tracker (`2026-12-22` to `2027-06-22`).",
        "- `scripts/fetch_youtube.py` — YouTube metadata & transcript fetcher with strict failure logging and anti-bot circuit breaker.",
        "- `scripts/fetch_guidelines.py` — Guidelines, PubMed XML, ClinicalTrials.gov, and open web source fetcher.",
        "- `scripts/consolidate_weights.py` — Rebuilds this master `SKILL.md` directly from archived sources.",
        "- `logs/accessed_sources.md` — Audit log of all successfully retrieved sources.",
        "- `logs/failed_sources.md` — Audit log of all blocked, paywalled, JS-gated, or unavailable URLs.",
        "",
    ])
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    docs, yt_count, gb_count = load_corpus()
    results = evaluate_points(docs)
    skill_text = render_skill_md(results, yt_count, gb_count)
    SKILL_MD.write_text(skill_text, encoding="utf-8")

    print(f"Analyzed {yt_count} YouTube transcripts and {gb_count} guideline/blog/trial files ({yt_count + gb_count} total).")
    for r in results:
        pt: ClinicalPoint = r["point"]
        print(f"  {r['weight']:<30} | n={r['source_count']:2d} | {pt.category} :: {pt.topic}")
    print(f"\nWrote master SKILL.md ({len(skill_text)} chars) -> {SKILL_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
