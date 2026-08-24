"""
Deterministic lookup logic for the Breast Cancer in Pregnancy Trimester
Safety Checker. No inference, no interpolation, no ML. Every function here
either returns data taken directly from knowledge_base.json, or an explicit
"insufficient_guidance" result.
"""
from __future__ import annotations

import json
from pathlib import Path

KB_PATH = Path(__file__).parent / "data" / "knowledge_base.json"

VALID_TRIMESTERS = (1, 2, 3)
VALID_INTERVENTION_TYPES = ("drug", "imaging", "surgery", "radiotherapy")

# ACOG convention. Boundaries are inclusive on the lower week of each
# trimester. Cited so the convention is auditable rather than assumed:
# American College of Obstetricians and Gynecologists, FAQ on prenatal
# development / trimester definitions.
TRIMESTER_BOUNDARIES = {
    1: (1, 13),
    2: (14, 27),
    3: (28, 42),
}


class InvalidInputError(ValueError):
    pass


def load_knowledge_base(path: Path = KB_PATH) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def gestational_week_to_trimester(week: int) -> int:
    """Deterministic mapping only. Raises on out-of-range input rather than
    guessing at a trimester."""
    if not isinstance(week, int):
        raise InvalidInputError("Gestational week must be an integer.")
    if week < 1 or week > 42:
        raise InvalidInputError("Gestational week must be between 1 and 42.")
    for trimester, (low, high) in TRIMESTER_BOUNDARIES.items():
        if low <= week <= high:
            return trimester
    raise InvalidInputError(f"No trimester mapping for week {week}.")


def list_interventions(kb: dict, intervention_type: str | None = None) -> list[dict]:
    """Returns the distinct (type, name) pairs present in the knowledge base,
    for populating the UI's dropdowns. No free-text matching anywhere in
    this tool -- the UI only ever offers names that actually exist in the
    knowledge base."""
    seen = {}
    for entry in kb["entries"]:
        if intervention_type and entry["intervention_type"] != intervention_type:
            continue
        key = (entry["intervention_type"], entry["intervention_name"])
        seen[key] = True
    return [
        {"intervention_type": t, "intervention_name": n}
        for (t, n) in sorted(seen.keys())
    ]


def lookup(kb: dict, intervention_type: str, intervention_name: str, trimester: int) -> dict:
    """
    Exact-match lookup only. Never guesses, never interpolates between
    trimesters, never falls back to general knowledge.

    Returns a dict:
      {
        "status": "match" | "insufficient_guidance",
        "query": {...},
        "results": [ <matching knowledge_base entries> ]   # empty if insufficient_guidance
      }
    """
    if intervention_type not in VALID_INTERVENTION_TYPES:
        raise InvalidInputError(f"Unknown intervention_type: {intervention_type!r}")
    if trimester not in VALID_TRIMESTERS:
        raise InvalidInputError(f"Trimester must be 1, 2, or 3, got: {trimester!r}")
    if not intervention_name or not intervention_name.strip():
        raise InvalidInputError("intervention_name is required.")

    matches = [
        entry
        for entry in kb["entries"]
        if entry["intervention_type"] == intervention_type
        and entry["intervention_name"] == intervention_name
        and entry["trimester"] == trimester
    ]

    query = {
        "intervention_type": intervention_type,
        "intervention_name": intervention_name,
        "trimester": trimester,
    }

    if not matches:
        return {"status": "insufficient_guidance", "query": query, "results": []}

    return {"status": "match", "query": query, "results": matches}
