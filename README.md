# Breast Cancer in Pregnancy — Trimester Safety Checker

A small, safety-first clinical research prototype. Given a proposed intervention
(a named drug, an imaging modality, or a treatment type such as surgery or
radiotherapy) and a stage of pregnancy, it returns a structured,
citation-linked safety status: **safe / caution / contraindicated /
insufficient guidance**.

It does **not** diagnose, does **not** recommend a treatment plan, and does
**not** generate free-text clinical advice. Every answer comes from a
structured data lookup against [`data/knowledge_base.json`](data/knowledge_base.json),
never from a generated sentence.

This tool is scoped deliberately narrowly, following a feasibility
assessment not included in this repo. In short: one cancer type (breast),
one question type, no machine learning, no free text, no patient data.

## ⚠️ Current status: the knowledge base is entirely placeholder data

**Every entry in `data/knowledge_base.json` has `"status":
"EXAMPLE_NEEDS_CLINICAL_REVIEW"`.** None of it is real clinical guidance. It
exists only to exercise the software (UI, lookup logic, tests) end-to-end.

**Do not show this tool to a clinician, or rely on any output from it, until
every entry has been:**

1. Checked against its cited primary source (ASCO Jan 2026 guideline,
   ESGO/INCIP 2025, ESMO 2022 breast consensus, NCCN Breast Cancer guideline
   pregnancy pathway, or UKTIS monographs) by a qualified clinician;
2. Updated with the real `status`, `notes`, `source_url_or_doi`, and
   `last_verified_date`; and
3. Reviewed via the versioning process in [`CHANGELOG.md`](CHANGELOG.md).

`tests/test_lookup.py` includes a test (`test_real_kb_file_loads_and_all_entries_are_placeholder`)
that will start failing — deliberately — the moment any entry is changed away
from `EXAMPLE_NEEDS_CLINICAL_REVIEW`, as a reminder to update this section
and get sign-off before shipping real content.

## Running it locally

```bash
cd breast-cancer-pregnancy-checker
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://localhost:5050`.

## Deploying to Render

The repo includes a [`render.yaml`](render.yaml) Blueprint, so Render can
configure the whole service from the repo itself:

1. Push this repo to GitHub (already done if you're reading this on GitHub).
2. In the Render dashboard: **New +** → **Blueprint** → connect this
   GitHub repo. Render will read `render.yaml` and propose a single free
   web service (`breast-cancer-pregnancy-checker`) with the build/start
   commands and `FLASK_DEBUG=0` already set. Click **Apply**.
3. First deploy takes a few minutes (installing Flask + gunicorn). After
   that, Render redeploys automatically on every push to `main`.

If you'd rather configure it by hand instead of via the Blueprint: **New +**
→ **Web Service** → connect the repo → Build command `pip install -r
requirements.txt` → Start command `gunicorn app:app --bind 0.0.0.0:$PORT`.

**Before you deploy, know what this means:** a Render web service is
reachable by anyone with the URL — there's no login. That's consistent with
this tool's design (no accounts, no patient data entry, nothing to protect
behind auth), but it does mean the knowledge base's placeholder/
`EXAMPLE_NEEDS_CLINICAL_REVIEW` status becomes publicly visible rather than
just local-only. The in-app disclaimer banner and the placeholder-data flag
on every result card are the safeguards here — don't remove or soften
either when deploying. On Render's free plan the service also spins down
after 15 minutes idle, so the first request after a quiet period takes
~30–50s to wake it back up; that's expected, not a bug.

## Running the tests

```bash
source venv/bin/activate
python -m pytest tests/ -v
# or, with no extra dependency:
python -m unittest discover -s tests -v
```

## Architecture

- `data/knowledge_base.json` — the entire knowledge base. Versioned,
  human-readable, hand-edited. Not a database, not scraped, not
  AI-generated.
- `lookup.py` — the only logic layer. A deterministic exact-match lookup
  function plus a gestational-week→trimester mapping (ACOG convention:
  T1 = weeks 1–13, T2 = 14–27, T3 = 28–42). No inference, no interpolation
  between trimesters, no fallback to general knowledge. If nothing matches,
  it returns `insufficient_guidance` — never a guess.
- `app.py` — a thin Flask layer exposing that lookup over three read-only
  endpoints (`/api/interventions`, `/api/gestational-week-to-trimester`,
  `/api/lookup`). No database, no user accounts, no server-side logging of
  query content, no write endpoints.
- `templates/`, `static/` — a single search screen. Dropdowns only for
  intervention name (populated live from the knowledge base) — there is no
  free-text drug-name search, specifically to avoid a near-miss string match
  silently returning the wrong drug's data. The disclaimer banner is
  rendered in the page template itself, not as JS that could be skipped, and
  has no close/dismiss control.
- `tests/test_lookup.py` — unit tests for the lookup function: exact match,
  no match, multiple matches for the same intervention/trimester (shown
  side-by-side, never silently resolved to one), and boundary checks on the
  trimester mapping.

No ML framework, no LLM in the answer path, no patient data entry field
anywhere in the UI, no persistence of any search a user makes.

## Design decisions worth flagging back to a clinical reviewer

- **Trimester boundary convention**: this build uses ACOG's week ranges
  (1–13 / 14–27 / 28–42). If your source guidelines use a different
  convention (e.g. 12/24 splits), `TRIMESTER_BOUNDARIES` in `lookup.py` is
  the single place to change it — and every guideline citation should be
  checked against whichever convention it itself uses.
- **Disagreeing sources**: if two cited guidelines give different guidance
  for the same drug and trimester, add both as separate knowledge-base
  entries (see `doxorubicin-t2` / `doxorubicin-t2-alt-source` in the seed
  data for the pattern). The UI shows all matching entries — it does not
  pick a winner.
- **No fuzzy or brand-name drug matching.** If a drug has a common brand
  name (e.g. Adriamycin for doxorubicin), either add it as a separate
  knowledge-base entry or extend the schema with an explicit `aliases`
  field and matching logic — don't add fuzzy string matching, which would
  reintroduce the near-miss risk this design avoids.

## Knowledge base versioning process

See [`CHANGELOG.md`](CHANGELOG.md). In short: every change to
`data/knowledge_base.json` gets a dated changelog entry naming what changed,
which source was consulted, and who (which clinician) verified it. Bump
`schema_version` in the JSON file only when the *shape* of an entry changes,
not for routine content updates.

## Regulatory and governance notes (see the feasibility document for full detail)

- Do not use with real or de-identified patient data. Synthetic /
  guideline-derived vignettes only, until formal ethics/IG approval is in
  place.
- Before any pilot beyond your own testing, seek a formal MHRA
  intended-use/classification determination; do not assume non-device
  status.
- If trialled inside any NHS setting, NHS DCB0129/DCB0160 apply from the
  first informal use — keep this repo's version history and this
  CHANGELOG as your audit trail from day one.
