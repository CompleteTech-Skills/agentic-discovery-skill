"""Contract checks for the discovery artifact recommendations."""

import json
import re
import unittest
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "references/template-index.json"
GUIDE = ROOT / "SKILL.md"
TABLE = ROOT / "references/use-case-decision-table.md"
CATALOG = ROOT / "references/discovery-catalog.md"


def _ids_from_guide(text):
    match = re.search(r"^## Artifact Selection Guide\s*$([\s\S]*?)(?=^## |\Z)", text, re.M)
    if not match:
        return []
    return re.findall(r"`([^`]+)`", match.group(1))


def _ids_from_table(text):
    ids = []
    for line in text.splitlines():
        if line.startswith("|"):
            columns = [column.strip() for column in line.strip("|").split("|")]
            if len(columns) > 1:
                ids.extend(re.findall(r"`([^`]+)`", columns[1]))
    return ids


def _catalog_sections(text):
    matches = list(re.finditer(r"^### ([a-z0-9-]+)\s*$", text, re.M))
    sections = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections.append((match.group(1), text[match.end():end]))
    return sections


def _audit_source(source, ids, index_ids, catalog_sections):
    errors = []
    counts = Counter(ids)
    for artifact, count in counts.items():
        if count > 1:
            errors.append(f"{source}: duplicate artifact {artifact}")
    index_counts = Counter(index_ids)
    for artifact, count in index_counts.items():
        if count > 1:
            errors.append(f"template-index.json: duplicate artifact {artifact}")
    for artifact in sorted(set(index_ids) - set(ids)):
        errors.append(f"{source}: missing artifact {artifact}")
    for artifact in sorted(set(ids) - set(index_ids)):
        errors.append(f"{source}: unknown artifact {artifact}")

    heading_counts = Counter(artifact for artifact, _ in catalog_sections)
    for artifact, count in heading_counts.items():
        if count > 1:
            errors.append(f"discovery-catalog.md: duplicate artifact {artifact}")
    catalog_ids = set(heading_counts)
    for artifact in sorted(set(index_ids) - catalog_ids):
        errors.append(f"discovery-catalog.md: missing artifact {artifact}")
    for artifact in sorted(catalog_ids - set(index_ids)):
        errors.append(f"discovery-catalog.md: unknown artifact {artifact}")
    for artifact, body in catalog_sections:
        if not body.strip():
            errors.append(f"discovery-catalog.md: empty body for artifact {artifact}")
    return errors


def _approval_errors(body):
    artifact = "human-approval-gate-checklist"
    categories = (
        "external communication",
        "production change",
        "purchase or financial action",
        "data export",
        "account, permission, or security change",
        "material business decision",
        "regulated or sensitive action",
    )
    errors = [
        f"discovery-catalog.md: {artifact} missing category {category}"
        for category in categories
        if f"- {category}" not in body
    ]
    for field in ("Specific approval points:\n{approval_points}", "Reviewer roles:\n{reviewer_roles}"):
        if field not in body:
            errors.append(f"discovery-catalog.md: {artifact} missing field {field.split(':', 1)[0]}")
    return errors


def _choice_errors(source, text, choices):
    errors = []
    lines = text.splitlines()
    for situation, artifact in choices.items():
        if not any(situation in line and f"`{artifact}`" in line for line in lines):
            errors.append(f"{source}: recommendation for {situation} should be {artifact}")
    return errors


class DiscoverySelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index_ids = [item["id"] for item in json.loads(INDEX.read_text())["templates"]]
        cls.guide_text = GUIDE.read_text()
        cls.table_text = TABLE.read_text()
        cls.catalog_text = CATALOG.read_text()
        cls.catalog_sections = _catalog_sections(cls.catalog_text)

    def assert_source_consistent(self, source, ids, catalog_sections=None):
        errors = _audit_source(
            source,
            ids,
            self.index_ids,
            self.catalog_sections if catalog_sections is None else catalog_sections,
        )
        self.assertEqual([], errors, "\n".join(errors))

    def test_artifact_selection_guide_matches_index_and_catalog(self):
        self.assert_source_consistent("SKILL.md Artifact Selection Guide", _ids_from_guide(self.guide_text))

    def test_decision_table_matches_index_and_catalog(self):
        self.assert_source_consistent("use-case-decision-table.md Template column", _ids_from_table(self.table_text))

    def test_catalog_bodies_are_present(self):
        errors = _audit_source("catalog", self.index_ids, self.index_ids, self.catalog_sections)
        self.assertEqual([], errors, "\n".join(errors))

    def test_template_index_has_no_duplicate_ids(self):
        errors = _audit_source("template-index.json", self.index_ids, self.index_ids, self.catalog_sections)
        self.assertEqual([], errors, "\n".join(errors))

    def test_recommendations_cover_key_discovery_choices(self):
        table_choices = {
            "Approval model unclear": "human-approval-gate-checklist",
            "Missing facts": "assumptions-and-unknowns-log",
            "Handoff to proposal/SOW": "requirements-brief-for-proposal-sow-handoff",
        }
        table_lines = self.table_text.splitlines()
        guide_choices = {
            "Approval and escalation design": "human-approval-gate-checklist",
            "Missing facts or assumptions": "assumptions-and-unknowns-log",
            "Handoff into proposal/SOW": "requirements-brief-for-proposal-sow-handoff",
        }
        guide_match = re.search(r"^## Artifact Selection Guide\s*$([\s\S]*?)(?=^## |\Z)", self.guide_text, re.M)
        self.assertIsNotNone(guide_match, "SKILL.md: missing Artifact Selection Guide")
        guide = guide_match.group(1)
        for situation, artifact in table_choices.items():
            with self.subTest(situation=situation):
                self.assertTrue(any(situation in line and f"`{artifact}`" in line for line in table_lines))
        for situation, artifact in guide_choices.items():
            with self.subTest(situation=situation):
                self.assertTrue(any(situation in line and f"`{artifact}`" in line for line in guide.splitlines()))
        self.assertEqual([], _choice_errors("use-case-decision-table.md", self.table_text, table_choices))

    def test_human_approval_checklist_keeps_review_categories_and_fields(self):
        bodies = dict(self.catalog_sections)
        body = bodies["human-approval-gate-checklist"]
        for category in (
            "external communication",
            "production change",
            "purchase or financial action",
            "data export",
            "account, permission, or security change",
            "material business decision",
            "regulated or sensitive action",
        ):
            with self.subTest(category=category):
                self.assertIn(f"- {category}", body)
        self.assertIn("Specific approval points:\n{approval_points}", body)
        self.assertIn("Reviewer roles:\n{reviewer_roles}", body)
        self.assertEqual([], _approval_errors(body))

    def test_mutations_report_source_and_artifact(self):
        # Swapping valid recommendations is caught by the situation-to-artifact check.
        choices = {
            "Approval model unclear": "human-approval-gate-checklist",
            "Missing facts": "assumptions-and-unknowns-log",
            "Handoff to proposal/SOW": "requirements-brief-for-proposal-sow-handoff",
        }
        swapped = self.table_text.replace(
            "| Approval model unclear | `human-approval-gate-checklist`",
            "| Approval model unclear | `assumptions-and-unknowns-log`",
        ).replace(
            "| Missing facts | `assumptions-and-unknowns-log`",
            "| Missing facts | `human-approval-gate-checklist`",
        )
        errors = _choice_errors("use-case-decision-table.md", swapped, choices)
        self.assertIn(
            "use-case-decision-table.md: recommendation for Approval model unclear should be human-approval-gate-checklist",
            errors,
        )

        # A repeated heading and an empty body identify the catalog artifact.
        duplicate_catalog = self.catalog_sections + [("human-approval-gate-checklist", "\n")]
        errors = _audit_source("decision table", _ids_from_table(self.table_text), self.index_ids, duplicate_catalog)
        self.assertIn("discovery-catalog.md: duplicate artifact human-approval-gate-checklist", errors)
        self.assertIn("discovery-catalog.md: empty body for artifact human-approval-gate-checklist", errors)

        # Dropping one review category gives a direct category-and-artifact assertion.
        body = dict(self.catalog_sections)["human-approval-gate-checklist"].replace("- data export\n", "")
        self.assertIn(
            "discovery-catalog.md: human-approval-gate-checklist missing category data export",
            _approval_errors(body),
        )


if __name__ == "__main__":
    unittest.main()
