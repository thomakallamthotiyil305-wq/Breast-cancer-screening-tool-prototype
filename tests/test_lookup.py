import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest

from lookup import (
    InvalidInputError,
    gestational_week_to_trimester,
    list_interventions,
    load_knowledge_base,
    lookup,
)


def make_kb(entries):
    return {"schema_version": "test", "entries": entries}


DOXO_T1 = {
    "id": "doxo-t1",
    "intervention_type": "drug",
    "intervention_name": "Doxorubicin",
    "trimester": 1,
    "status": "EXAMPLE_NEEDS_CLINICAL_REVIEW",
    "notes": "note",
    "source_citation": "cite",
    "source_url_or_doi": "url",
    "last_verified_date": None,
}

DOXO_T2_A = {**DOXO_T1, "id": "doxo-t2-a", "trimester": 2, "source_citation": "cite-a"}
DOXO_T2_B = {**DOXO_T1, "id": "doxo-t2-b", "trimester": 2, "source_citation": "cite-b"}
MRI_T1 = {**DOXO_T1, "id": "mri-t1", "intervention_type": "imaging", "intervention_name": "MRI"}


class TestGestationalWeekToTrimester(unittest.TestCase):
    def test_first_trimester_boundaries(self):
        self.assertEqual(gestational_week_to_trimester(1), 1)
        self.assertEqual(gestational_week_to_trimester(13), 1)

    def test_second_trimester_boundaries(self):
        self.assertEqual(gestational_week_to_trimester(14), 2)
        self.assertEqual(gestational_week_to_trimester(27), 2)

    def test_third_trimester_boundaries(self):
        self.assertEqual(gestational_week_to_trimester(28), 3)
        self.assertEqual(gestational_week_to_trimester(42), 3)

    def test_out_of_range_raises(self):
        with self.assertRaises(InvalidInputError):
            gestational_week_to_trimester(0)
        with self.assertRaises(InvalidInputError):
            gestational_week_to_trimester(43)

    def test_non_integer_raises(self):
        with self.assertRaises(InvalidInputError):
            gestational_week_to_trimester("22")  # type: ignore[arg-type]


class TestLookup(unittest.TestCase):
    def test_exact_match_single_result(self):
        kb = make_kb([DOXO_T1, DOXO_T2_A])
        result = lookup(kb, "drug", "Doxorubicin", 1)
        self.assertEqual(result["status"], "match")
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["id"], "doxo-t1")

    def test_no_match_returns_insufficient_guidance(self):
        kb = make_kb([DOXO_T1])
        result = lookup(kb, "drug", "Doxorubicin", 3)
        self.assertEqual(result["status"], "insufficient_guidance")
        self.assertEqual(result["results"], [])

    def test_no_match_for_unknown_intervention_name(self):
        kb = make_kb([DOXO_T1])
        result = lookup(kb, "drug", "Some Other Drug", 1)
        self.assertEqual(result["status"], "insufficient_guidance")

    def test_multiple_matches_same_intervention_and_trimester(self):
        kb = make_kb([DOXO_T2_A, DOXO_T2_B])
        result = lookup(kb, "drug", "Doxorubicin", 2)
        self.assertEqual(result["status"], "match")
        self.assertEqual(len(result["results"]), 2)
        ids = {r["id"] for r in result["results"]}
        self.assertEqual(ids, {"doxo-t2-a", "doxo-t2-b"})

    def test_does_not_cross_intervention_type(self):
        kb = make_kb([DOXO_T1, MRI_T1])
        result = lookup(kb, "imaging", "Doxorubicin", 1)
        self.assertEqual(result["status"], "insufficient_guidance")

    def test_does_not_interpolate_across_trimesters(self):
        kb = make_kb([DOXO_T1])
        result = lookup(kb, "drug", "Doxorubicin", 2)
        self.assertEqual(result["status"], "insufficient_guidance")

    def test_invalid_intervention_type_raises(self):
        kb = make_kb([DOXO_T1])
        with self.assertRaises(InvalidInputError):
            lookup(kb, "not-a-type", "Doxorubicin", 1)

    def test_invalid_trimester_raises(self):
        kb = make_kb([DOXO_T1])
        with self.assertRaises(InvalidInputError):
            lookup(kb, "drug", "Doxorubicin", 4)

    def test_empty_intervention_name_raises(self):
        kb = make_kb([DOXO_T1])
        with self.assertRaises(InvalidInputError):
            lookup(kb, "drug", "", 1)


class TestListInterventions(unittest.TestCase):
    def test_lists_distinct_interventions(self):
        kb = make_kb([DOXO_T1, DOXO_T2_A, MRI_T1])
        items = list_interventions(kb)
        names = {i["intervention_name"] for i in items}
        self.assertEqual(names, {"Doxorubicin", "MRI"})

    def test_filters_by_intervention_type(self):
        kb = make_kb([DOXO_T1, MRI_T1])
        items = list_interventions(kb, "imaging")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["intervention_name"], "MRI")


class TestRealKnowledgeBaseLoads(unittest.TestCase):
    def test_real_kb_file_loads_and_all_entries_are_placeholder(self):
        kb = load_knowledge_base()
        self.assertGreater(len(kb["entries"]), 0)
        for entry in kb["entries"]:
            self.assertEqual(
                entry["status"],
                "EXAMPLE_NEEDS_CLINICAL_REVIEW",
                f"Entry {entry['id']} has a non-placeholder status but has not "
                f"been through the clinical audit process described in README.md.",
            )


if __name__ == "__main__":
    unittest.main()
