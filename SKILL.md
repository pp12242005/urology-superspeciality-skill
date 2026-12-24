---
name: urology-superspeciality-skill
description: Evidence-weighted super-speciality urology surgical and clinical decision-support skill grounded in verified 2026 AUA/EAU guidelines, PubMed summaries, ClinicalTrials.gov records, and rolling 6-month innovation tracking.
---

# Super-Speciality Urology Surgical & Clinical Decision-Support Skill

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
> **Clinical Disclaimer:** This output is AI-generated clinical decision support for informational and educational use only. It is not a substitute for professional medical judgment, diagnosis, or treatment. A qualified urologist must verify all findings, drug doses, and surgical decisions.

---

## Evidence Consolidation & Source Coverage Audit

- **Generated (UTC):** 2026-12-24 08:33 UTC by `scripts/consolidate_weights.py`
- **Independent Sources Analyzed:** **19** total (**0** YouTube transcript JSON files in `data/youtube_transcripts/`; **19** guideline/trial/innovation Markdown files in `data/guidelines_and_blogs/`)
- **Weighted Clinical Entries (25 total):** **19** `[HIGH WEIGHT - Consensus]`, **0** `[MEDIUM WEIGHT]`, **5** `[EMERGING / 6-MONTH HORIZON]`, **1** `[SINGLE SOURCE - Verify]`
- **Weighting Rules:**
  - `[HIGH WEIGHT - Consensus]` — Repeated across **3+ independent sources** or explicitly backed by **2026 AUA/EAU guidelines**.
  - `[MEDIUM WEIGHT]` — Supported by **2 independent sources**.
  - `[EMERGING / 6-MONTH HORIZON]` — New innovation or active trial data; **investigational/emerging — not standard of care**.
- **Audit Logs & Horizon Tracker:** See `logs/accessed_sources.md`, `logs/failed_sources.md`, and `data/innovations_next_6m.md`.
- **YouTube Transcript Gap Notice:** `data/youtube_transcripts/` currently holds **0** transcripts because YouTube returned anti-bot verification on the cloud VM IP (see `logs/failed_sources.md`). No video content was fabricated. Re-run `scripts/fetch_youtube.py` locally and then re-run `scripts/consolidate_weights.py` to fold video transcripts into the source counts.

---

## Evidence-Weighted Clinical Knowledge Base

### Red-Flag Emergencies

> **Always screen first (Operating Rule #2):** obstructing stone + fever/urosepsis, testicular torsion, Fournier's gangrene, acute urinary retention with renal failure, and gross hematuria with clot retention. *(Only the items below carry automated counts from the currently archived files.)*

#### [HIGH WEIGHT - Consensus] Acute Renal Colic & Stone Management Updates
- **Statement:** Renal colic evaluation and management recommendations were formally revised in the 2026 EAU Urolithiasis Guidelines; always screen patients presenting with acute stone pain for obstructing stone + fever/infection (urosepsis) and perform immediate decompression.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Note:** Specific urosepsis antibiotic regimens/doses are not contained in the archived abstract summaries.
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`

#### [HIGH WEIGHT - Consensus] Antithrombotic / Bleeding Risk in Stone Procedures
- **Statement:** Evaluate bleeding and antithrombotic status prior to urinary stone intervention; 2026 EAU Urolithiasis updated Section 3.4.8.b and Table 3.11 for antithrombotic therapy management around stone removal.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`

### Clinical Recommendations

#### [HIGH WEIGHT - Consensus] BPH/LUTS Shared Decision-Making & Behavioral/Medical Care
- **Statement:** Management of LUTS attributed to BPH emphasizes shared decision-making balancing efficacy, durability, and adverse events, starting with evaluation and non-procedural (behavioral/lifestyle and medical) interventions.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_bph_luts_pubmed.md`, `data/guidelines_and_blogs/aua_2026_kidney_ureteral_stones_pubmed.md`

#### [HIGH WEIGHT - Consensus] LUTS/BPH Medication Safety Disclosures (Ophthalmologic & Prostate Cancer AS)
- **Statement:** 2026 AUA BPH Part II explicitly highlights disclosing unique medication risks to special populations, including patients undergoing ophthalmologic surgery (intraoperative floppy iris syndrome risk) and patients on active surveillance for prostate cancer.
- **Independent Sources Matched:** 1 | Backed by 2026 AUA/EAU guideline
- **Agents Mentioned (No Doses in Archive):** Alpha-blockers, 5-alpha reductase inhibitors, PDE5 inhibitors `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`
- **Note:** No specific drug doses appear in the archived PubMed abstracts. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_bph_luts_pubmed.md`

#### [HIGH WEIGHT - Consensus] 2026 Stone Guideline — Comprehensive Surgical & Metabolic Updates
- **Statement:** Both 2026 AUA (Parts I–III) and 2026 EAU Urolithiasis Guidelines updated evidence across renal colic, medical expulsive therapy (MET), shockwave lithotripsy (including antibiotic prophylaxis), ureteroscopy, percutaneous nephrolithotomy, radiation protection, and stone prevention/metabolic evaluation.
- **Independent Sources Matched:** 3 | Backed by 2026 AUA/EAU guideline
- **Agents Mentioned (No Doses in Archive):** MET agents, Prophylactic antibiotics `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`
- **Note:** No dosing tables included in archived summaries. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`, `data/guidelines_and_blogs/innovation_padeliporfin_impactbiotech_2026.md`

#### [HIGH WEIGHT - Consensus] 2026 NMIBC Risk Stratification & Surveillance
- **Statement:** Use updated 2026 AUA/SUO and EAU NMIBC risk-stratification frameworks incorporating pathologic stage/grade (Ta, T1, CIS), variant/subtype histologies, enhanced cystoscopy (e.g., blue light), and evolving urinary biomarkers to estimate recurrence and progression risk.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_nmibc_pubmed.md`, `data/guidelines_and_blogs/eau_2026_nmibc.md`

#### [HIGH WEIGHT - Consensus] BCG & Bladder-Preserving Therapies in NMIBC
- **Statement:** Intravesical BCG (induction/maintenance) remains central for high-risk NMIBC; during BCG shortages or BCG-unresponsive disease, updated literature highlights sequential intravesical chemotherapy, gene-based therapy, IL-15 superagonist, checkpoint inhibitors, and controlled-release intravesical platforms.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Agents Mentioned (No Doses in Archive):** Intravesical BCG, Intravesical chemotherapy, Checkpoint inhibitors / gene therapy `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`
- **Note:** Archived abstracts do not supply dosing schedules. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_nmibc_pubmed.md`, `data/guidelines_and_blogs/eau_2026_nmibc.md`

#### [HIGH WEIGHT - Consensus] 2026 Advanced Prostate Cancer Continuum (BCR, mHSPC, mCRPC)
- **Statement:** Follow the 2026 AUA/SUO Advanced Prostate Cancer Amendment (Parts I & II) and EAU 2026 Prostate Cancer Guidelines across biochemically recurrent (BCR), metastatic hormone-sensitive (mHSPC), and metastatic castration-resistant prostate cancer (mCRPC) with multidisciplinary imaging input (ESUR/EANM).
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_advanced_prostate_cancer_pubmed.md`, `data/guidelines_and_blogs/eau_2026_prostate_cancer.md`

#### [HIGH WEIGHT - Consensus] Guidelines Do Not Replace Individualized Clinical Expertise
- **Statement:** Multiple 2026 EAU guidelines explicitly emphasize that guideline recommendations support—but never replace—individualized clinical judgment, patient preferences, and local clinical circumstances.
- **Independent Sources Matched:** 4 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_male_luts_bph.md`, `data/guidelines_and_blogs/eau_2026_nmibc.md`, `data/guidelines_and_blogs/eau_2026_prostate_cancer.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis.md`

### Surgical Indications

#### [HIGH WEIGHT - Consensus] Procedural/Surgical Selection for LUTS/BPH
- **Statement:** Procedural and surgical BPH interventions should be selected based on individual patient characteristics, balancing symptom-relief efficacy, durability, prostate anatomy, and procedure-specific adverse effects (e.g., ejaculatory/sexual function).
- **Independent Sources Matched:** 1 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_bph_luts_pubmed.md`

#### [HIGH WEIGHT - Consensus] Stone Surgery Modality Selection (URS/RIRS, PCNL, SWL)
- **Statement:** Surgical management of kidney and/or ureteral stones is tailored across retrograde/antegrade ureteroscopy (URS/RIRS), percutaneous nephrolithotomy (PCNL), and extracorporeal shockwave lithotripsy (SWL) according to stone location, composition, size, and patient factors.
- **Independent Sources Matched:** 3 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`, `data/guidelines_and_blogs/innovation_padeliporfin_impactbiotech_2026.md`

#### [HIGH WEIGHT - Consensus] NMIBC Resection & Repeat TURBT Considerations
- **Statement:** Primary NMIBC management relies on high-quality transurethral resection (TURBT) capturing detrusor muscle (DM) for accurate staging; meta-analytic data evaluate whether complete initial en-bloc resection reduces residual tumor and repeat TURBT (reTURB) necessity.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_nmibc_pubmed.md`, `data/guidelines_and_blogs/innovation_en_bloc_turbt_pubmed.md`

#### [EMERGING / 6-MONTH HORIZON] Low-Grade Upper Tract Urothelial Carcinoma (LG-UTUC) Kidney-Sparing Therapy
- **Statement:** Patients with new or recurrent, low-grade, noninvasive upper tract urothelial carcinoma (renal pelvis/calyces or ureter) are active clinical candidates for investigational kidney-sparing endoluminal VTP therapy (`NCT04620239`).
- **Independent Sources Matched:** 2
- **Agents Mentioned (No Doses in Archive):** Padeliporfin `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`
- **Note:** Investigational indication (Phase 3 ENLIGHTED trial). [VERIFY DOSE WITH CLINICIAN / PHARMACIST]
- **Supporting Files:** `data/guidelines_and_blogs/innovation_padeliporfin_impactbiotech_2026.md`, `data/guidelines_and_blogs/trial_enlighted_padeliporfin_vtp.md`

### Differential Diagnoses

#### [HIGH WEIGHT - Consensus] Non-Neurogenic Male LUTS Etiology vs Histologic BPH
- **Statement:** Both 2026 AUA and EAU guidelines distinguish histologic BPH from benign prostatic obstruction (BPO, urodynamic) and non-neurogenic LUTS, which can originate from bladder, prostate, urethral, or systemic/neurogenic pathology.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_bph_luts_pubmed.md`, `data/guidelines_and_blogs/eau_2026_male_luts_bph.md`

#### [HIGH WEIGHT - Consensus] Bladder Cancer Disease Spectrum & Separate Guideline Entities
- **Statement:** Distinguish non-muscle-invasive urothelial carcinoma (Ta, T1, CIS) from muscle-invasive and metastatic bladder cancer (MIBC), upper tract urothelial carcinoma (UTUC), primary urethral carcinoma (PUC), and variant/subtype histologies.
- **Independent Sources Matched:** 4 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_nmibc_pubmed.md`, `data/guidelines_and_blogs/eau_2026_nmibc.md`, `data/guidelines_and_blogs/innovation_en_bloc_turbt_pubmed.md`, `data/guidelines_and_blogs/trial_en_bloc_turbt.md`

#### [HIGH WEIGHT - Consensus] Urinary Stone Composition & Calcium Stone Disorders
- **Statement:** Classify stone etiology across stone composition categories and metabolic disorders (including calcium stone disorders) using updated adult urinary laboratory reference values.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`

#### [HIGH WEIGHT - Consensus] Prostate Cancer Disease-State Stratification
- **Statement:** Classify prostate cancer accurately across localized (including intermediate-risk), biochemically recurrent (BCR without metastases after local therapy), mHSPC, and mCRPC states before selecting local, ablative, or systemic therapy.
- **Independent Sources Matched:** 4 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_advanced_prostate_cancer_pubmed.md`, `data/guidelines_and_blogs/innovation_tulsa_captain_sir_2026.md`, `data/guidelines_and_blogs/innovation_tulsa_yale_2026.md`, `data/guidelines_and_blogs/trial_captain_tulsa.md`

#### [SINGLE SOURCE - Verify] NMIBC Staging Quality: Detrusor Muscle & Specimen Architecture
- **Statement:** Pathologic NMIBC risk classification depends on adequate detrusor muscle sampling and intact specimen margins/orientation; comparative non-guideline evidence assesses en-bloc specimen retrieval vs conventional piecemeal TURBT.
- **Independent Sources Matched:** 1
- **Note:** Supported by comparative ERBT literature & trial protocol; verify against primary 2026 NMIBC pathology guidance.
- **Supporting Files:** `data/guidelines_and_blogs/innovation_en_bloc_turbt_pubmed.md`

### Procedural Next Steps

#### [HIGH WEIGHT - Consensus] Diagnostic Workup & Follow-Up Framework in Male LUTS/BPH
- **Statement:** Perform focused history, physical exam, targeted diagnostic tests, and structured patient counseling within a shared decision-making framework before initiating or escalating medical or procedural therapy.
- **Independent Sources Matched:** 1 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_bph_luts_pubmed.md`

#### [HIGH WEIGHT - Consensus] Enhanced Cystoscopy, Biomarkers & Multidisciplinary Oncology Pathways
- **Statement:** Integrate enhanced cystoscopy, pathologic staging/grading with detrusor muscle verification, urinary/molecular biomarkers (e.g., ctDNA/utDNA under study), and guideline-aligned follow-up protocols across bladder and prostate cancer pathways.
- **Independent Sources Matched:** 3 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/aua_2026_nmibc_pubmed.md`, `data/guidelines_and_blogs/eau_2026_nmibc.md`, `data/guidelines_and_blogs/eau_2026_prostate_cancer.md`

#### [HIGH WEIGHT - Consensus] Radiation Safety & Endourologic Technical Standards
- **Statement:** Follow updated 2026 EAU endourology technical guidance including radiation exposure and protection measures during ureteroscopy (rigid/semi-rigid, retrograde/antegrade) and PCNL.
- **Independent Sources Matched:** 2 | Backed by 2026 AUA/EAU guideline
- **Supporting Files:** `data/guidelines_and_blogs/eau_2026_urolithiasis.md`, `data/guidelines_and_blogs/eau_2026_urolithiasis_changes.md`

### Emerging / 6-Month Horizon Innovations

#### [EMERGING / 6-MONTH HORIZON] Break Wave™ Burst-Wave Lithotripsy (Investigational Post-Launch Rollout)
- **Statement:** Noninvasive, anesthesia-free burst-wave ultrasound lithotripsy (SonoMotion Break Wave) received FDA 510(k) clearances (initial K252913 Jan 2026; compact probe K261086 Apr/May 2026) and met SOUND pivotal trial primary endpoints; early US site-of-care adoption is rolling out in H1 2027. Mark as emerging/new technology pending long-term comparative real-world data.
- **Independent Sources Matched:** 3
- **Supporting Files:** `data/guidelines_and_blogs/innovation_break_wave_biospace_may2026.md`, `data/guidelines_and_blogs/innovation_break_wave_fda_k252913.md`, `data/guidelines_and_blogs/innovation_break_wave_fda_k261086.md`

#### [EMERGING / 6-MONTH HORIZON] Padeliporfin Vascular-Targeted Photodynamic Therapy (VTP — ENLIGHTED Phase 3)
- **Statement:** Non-thermal, drug-activated endoluminal therapy for low-grade UTUC (`NCT04620239`). SUO 2026 data reported 71% CR (59/83 evaluable) and 70.4% sustained CR ≥12 months in MTP completers; all 91 patients completed treatment June 2026. Topline readout expected Q1 2027 (NDA planned H2 2027). Investigational — not yet standard of care.
- **Independent Sources Matched:** 2
- **Agents Mentioned (No Doses in Archive):** Padeliporfin `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`
- **Note:** Investigational agent. Do not prescribe or cite dosing outside approved trials. [VERIFY DOSE WITH CLINICIAN / PHARMACIST]
- **Supporting Files:** `data/guidelines_and_blogs/innovation_padeliporfin_impactbiotech_2026.md`, `data/guidelines_and_blogs/trial_enlighted_padeliporfin_vtp.md`

#### [EMERGING / 6-MONTH HORIZON] MRI-Guided TULSA vs Robotic Prostatectomy (CAPTAIN Trial)
- **Statement:** Randomized controlled trial (`NCT05027477`, 212 men across 23 centers, 2022–2025) comparing MRI-guided transurethral ultrasound ablation (TULSA) vs robotic radical prostatectomy for localized intermediate-risk prostate cancer. SIR 2026 reported faster recovery, less blood loss, less pain, and same-day discharge; 10-year longitudinal oncologic/functional follow-up is ongoing.
- **Independent Sources Matched:** 3
- **Supporting Files:** `data/guidelines_and_blogs/innovation_tulsa_captain_sir_2026.md`, `data/guidelines_and_blogs/innovation_tulsa_yale_2026.md`, `data/guidelines_and_blogs/trial_captain_tulsa.md`

#### [EMERGING / 6-MONTH HORIZON] En-Bloc Resection of Bladder Tumor (ERBT / Holmium Laser & Robotic eTURBT)
- **Statement:** 2026 meta-analysis of 16 RCTs (n=2,654, `PMID 42492319`) and comparative cohorts (`PMID 41579322`) show shorter catheterization/LOS, reduced obturator reflex, and higher detrusor muscle inclusion (~93% HoL-ERBT vs ~66% monopolar cTURBT) with comparable short-term oncologic outcomes; spatial transcriptomics (`PMID 41981124`) leverages intact 3D ERBT specimens.
- **Independent Sources Matched:** 2
- **Supporting Files:** `data/guidelines_and_blogs/innovation_en_bloc_turbt_pubmed.md`, `data/guidelines_and_blogs/trial_en_bloc_turbt.md`

---

## Drug Dosing Integrity Policy

- **Zero doses are reproduced in this generated knowledge base** because the archived 2026 PubMed abstracts, EAU overview pages, and trial summaries do not contain verified dosing schedules.
- Whenever a clinician asks for a specific dose, consult the primary prescribing label / full 2026 AUA or EAU guideline / institutional antibiogram and tag every cited dose with `[VERIFY DOSE WITH CLINICIAN / PHARMACIST]`.

## Repository Directory Map

- `data/youtube_transcripts/` — Verified YouTube transcripts JSON files (currently empty pending local run; see `logs/failed_sources.md`).
- `data/guidelines_and_blogs/` — Archived 2026 AUA/EAU PubMed XML summaries, EAU HTML overviews, ClinicalTrials.gov v2 API records, FDA/BioSpace/ImPact Biotech/SIR/Yale reports.
- `data/innovations_next_6m.md` — Rolling 6-month innovation horizon tracker (`2026-12-22` to `2027-06-22`).
- `scripts/fetch_youtube.py` — YouTube metadata & transcript fetcher with strict failure logging and anti-bot circuit breaker.
- `scripts/fetch_guidelines.py` — Guidelines, PubMed XML, ClinicalTrials.gov, and open web source fetcher.
- `scripts/consolidate_weights.py` — Rebuilds this master `SKILL.md` directly from archived sources.
- `logs/accessed_sources.md` — Audit log of all successfully retrieved sources.
- `logs/failed_sources.md` — Audit log of all blocked, paywalled, JS-gated, or unavailable URLs.
