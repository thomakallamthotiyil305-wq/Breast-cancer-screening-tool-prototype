# Changelog

All notable changes to this project, and — critically — to
`data/knowledge_base.json`, are recorded here. This file is part of the
audit trail referenced in the feasibility document's regulatory/safety
posture section (NHS DCB0129/DCB0160 expect a documented clinical risk
assessment and version history from day one).

## Knowledge base entry format

Every knowledge-base change gets an entry below with:
- **Date**
- **What changed** (which entry id(s), what field(s))
- **Source consulted** (exact guideline + section/page if possible)
- **Verified by** (name/role of the qualified clinician who checked it)

Routine content corrections do not require a `schema_version` bump. Only
bump `schema_version` in `knowledge_base.json` when the *shape* of an entry
changes (a field added/removed/renamed), and note the migration here.

---

## [Unreleased]

### Software
- Added `gunicorn` and a Render Blueprint (`render.yaml`) for public
  deployment; `debug` mode defaults off and stays off in production
  (`FLASK_DEBUG=0` pinned in the Blueprint). Verified locally that gunicorn
  serves the app, static assets, and all API routes identically to the dev
  server before this was pushed.
- Initial prototype build: Flask app, deterministic lookup function,
  gestational-week-to-trimester mapping (ACOG convention), single search
  screen with non-dismissable disclaimer banner, unit tests for the lookup
  logic.
- `data/knowledge_base.json` seeded with 7 **placeholder** entries
  (`EXAMPLE_NEEDS_CLINICAL_REVIEW`) across drug / imaging / radiotherapy /
  surgery, spanning trimesters 1–2, to exercise every UI and logic path
  including the multiple-sources-disagree display case. None of this
  content is real clinical guidance. See README.md.
- `schema_version`: `0.1.0`.

### Knowledge base content
- No entries have been clinically verified yet. Nothing to log here until
  the content audit (README.md, "Current status") happens.
