"""Standard-library unittest coverage for the local discovery CLI workflow."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_discovery.py"
INDEX_JSON = ROOT / "references" / "template-index.json"
CATALOG_MD = ROOT / "references" / "discovery-catalog.md"
DECISION_TABLE_MD = ROOT / "references" / "use-case-decision-table.md"


def load_index() -> list[dict[str, str]]:
    data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
    return data["templates"]


def catalog_sections() -> list[tuple[str, str]]:
    text = CATALOG_MD.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^### (?P<id>[^\n]+)\n(?P<body>.*?)(?=^### |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    return [(match.group("id").strip(), match.group("body").strip()) for match in pattern.finditer(text)]


def decision_table_ids() -> list[str]:
    text = DECISION_TABLE_MD.read_text(encoding="utf-8")
    pattern = re.compile(r"^\|[^|]+\|\s*`([^`]+)`\s*\|", re.MULTILINE)
    return [match.group(1).strip() for match in pattern.finditer(text)]


def artifact_type_line(body: str) -> str:
    for line in body.splitlines():
        if line.startswith("Artifact Type:"):
            return line.strip()
    return ""


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd or ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class DiscoveryCliTests(unittest.TestCase):
    def test_index_catalog_and_decision_table_have_unique_matching_ids(self) -> None:
        index_ids = [item["id"] for item in load_index()]
        catalog_ids = [template_id for template_id, _ in catalog_sections()]
        table_ids = decision_table_ids()

        self.assertTrue(index_ids)
        self.assertEqual(len(index_ids), len(set(index_ids)), "Duplicate IDs in template-index.json")
        self.assertEqual(len(catalog_ids), len(set(catalog_ids)), "Duplicate headings in discovery-catalog.md")
        self.assertEqual(len(table_ids), len(set(table_ids)), "Duplicate IDs in use-case-decision-table.md")

        self.assertEqual(set(index_ids), set(catalog_ids))
        self.assertEqual(set(index_ids), set(table_ids))

    def test_list_order_and_fields(self) -> None:
        expected = [f"{item['id']}\t{item['stage']}\t{item['type']}" for item in load_index()]
        result = run_cli("--list")

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.splitlines()
        self.assertEqual(lines, expected)
        for line in lines:
            self.assertEqual(len(line.split("\t")), 3)

    def test_list_filters_stage_type_combined_and_empty(self) -> None:
        templates = load_index()
        cases = [
            ("stage_only", ("--list", "--stage", "readiness"), lambda t: t["stage"] == "readiness"),
            ("type_only", ("--list", "--type", "checklist"), lambda t: t["type"] == "checklist"),
            (
                "stage_and_type",
                ("--list", "--stage", "readiness", "--type", "checklist"),
                lambda t: t["stage"] == "readiness" and t["type"] == "checklist",
            ),
            ("empty_combination", ("--list", "--stage", "intake", "--type", "map"), lambda _t: False),
            ("empty_unknown_stage", ("--list", "--stage", "no-such-stage"), lambda _t: False),
            ("empty_unknown_type", ("--list", "--type", "no-such-type"), lambda _t: False),
        ]

        for name, args, predicate in cases:
            with self.subTest(case=name):
                expected = [
                    f"{item['id']}\t{item['stage']}\t{item['type']}"
                    for item in templates
                    if predicate(item)
                ]
                result = run_cli(*args)
                self.assertEqual(result.returncode, 0, msg=result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_every_template_renders_own_body_without_adjacent_material(self) -> None:
        sections = catalog_sections()
        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)
            for idx, (template_id, body) in enumerate(sections):
                with self.subTest(template=template_id):
                    result = run_cli("--template", template_id, "--no-pdf", cwd=tmp)
                    self.assertEqual(result.returncode, 0, msg=result.stderr)
                    self.assertEqual(result.stderr, "")
                    rendered = result.stdout.strip()
                    self.assertEqual(rendered, body)
                    self.assertNotIn("### ", rendered)

                    for neighbor_idx in (idx - 1, idx + 1):
                        if 0 <= neighbor_idx < len(sections):
                            neighbor_id, neighbor_body = sections[neighbor_idx]
                            self.assertNotIn(f"### {neighbor_id}", rendered)
                            neighbor_type = artifact_type_line(neighbor_body)
                            if neighbor_type:
                                self.assertNotIn(neighbor_type, rendered)

                    self.assertEqual(list(tmp.iterdir()), [])

    def test_var_substitution_repeated_embedded_equals_unicode_and_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)

            result = run_cli(
                "--template",
                "client-intake-questionnaire",
                "--var",
                "client_name=First Synthetic",
                "--var",
                "client_name=Café René — 日本語",
                "--var",
                "workflow=tier=1=triage",
                "--no-pdf",
                cwd=tmp,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertIn("Client: Café René — 日本語", result.stdout)
            self.assertNotIn("First Synthetic", result.stdout)
            self.assertIn("Workflow under consideration: tier=1=triage", result.stdout)

            approval = run_cli(
                "--template",
                "human-approval-gate-checklist",
                "--var",
                "workflow=invoice=exception=review",
                "--no-pdf",
                cwd=tmp,
            )
            self.assertEqual(approval.returncode, 0, msg=approval.stderr)
            self.assertIn("Workflow: invoice=exception=review", approval.stdout)
            self.assertIn("{approval_points}", approval.stdout)
            self.assertIn("{reviewer_roles}", approval.stdout)

            future_state = run_cli(
                "--template",
                "future-state-agentic-workflow-map",
                "--var",
                "workflow=ticket=routing",
                "--no-pdf",
                cwd=tmp,
            )
            self.assertEqual(future_state.returncode, 0, msg=future_state.stderr)
            self.assertIn("{approval_points}", future_state.stdout)
            self.assertIn("{agent_responsibilities}", future_state.stdout)
            self.assertIn("{logging_needs}", future_state.stdout)
            self.assertEqual(list(tmp.iterdir()), [])

    def test_errors_fail_without_writing_artifacts(self) -> None:
        error_cases = [
            ("unknown_template", ["--template", "unknown-discovery-template"], "Unknown template"),
            ("missing_selection", [], "provide --list or --template"),
            ("var_missing_equals", ["--template", "client-intake-questionnaire", "--var", "no_equals"], "key=value"),
            ("var_empty_key", ["--template", "client-intake-questionnaire", "--var", "=value"], "key cannot be empty"),
            ("var_whitespace_key", ["--template", "client-intake-questionnaire", "--var", "   =value"], "key cannot be empty"),
        ]

        for name, base_args, expected_error in error_cases:
            with self.subTest(case=name):
                with tempfile.TemporaryDirectory() as tmp_name:
                    tmp = Path(tmp_name)
                    out_pdf = tmp / "nested" / "artifact.pdf"
                    out_md = tmp / "nested" / "artifact.md"
                    out_png = tmp / "nested" / "artifact.png"
                    result = run_cli(
                        *base_args,
                        "--out",
                        str(out_pdf),
                        "--markdown-out",
                        str(out_md),
                        "--png",
                        str(out_png),
                        cwd=tmp,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected_error, result.stderr)
                    self.assertFalse(out_pdf.exists())
                    self.assertFalse(out_md.exists())
                    self.assertFalse(out_png.exists())
                    self.assertEqual(list(tmp.iterdir()), [])

    def test_no_pdf_suppresses_all_requested_output_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)
            out_pdf = tmp / "nested" / "artifact.pdf"
            out_md = tmp / "nested" / "artifact.md"
            out_png = tmp / "nested" / "artifact.png"

            result = run_cli(
                "--template",
                "client-intake-questionnaire",
                "--var",
                "client_name=SyntheticOrg",
                "--out",
                str(out_pdf),
                "--markdown-out",
                str(out_md),
                "--png",
                str(out_png),
                "--no-pdf",
                cwd=tmp,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertIn("Client: SyntheticOrg", result.stdout)
            self.assertFalse(out_pdf.exists())
            self.assertFalse(out_md.exists())
            self.assertFalse(out_png.exists())
            self.assertEqual(list(tmp.iterdir()), [])

    def test_unavailable_reportlab_yields_markdown_with_diagnostic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_name:
            tmp = Path(tmp_name)
            out_pdf = tmp / "nested" / "artifact.pdf"
            out_md = tmp / "nested" / "artifact.md"
            out_png = tmp / "nested" / "artifact.png"
            runner = (
                "import runpy, sys\n"
                "sys.modules['reportlab'] = None\n"
                "sys.argv = sys.argv[1:]\n"
                "runpy.run_path(sys.argv[0], run_name='__main__')\n"
            )
            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    runner,
                    str(SCRIPT),
                    "--template",
                    "client-intake-questionnaire",
                    "--var",
                    "client_name=SyntheticOrg",
                    "--out",
                    str(out_pdf),
                    "--markdown-out",
                    str(out_md),
                    "--png",
                    str(out_png),
                ],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("Client: SyntheticOrg", result.stdout)
            self.assertIn("{workflow}", result.stdout)
            self.assertIn("[skip PDF]", result.stderr)
            self.assertIn("reportlab", result.stderr.lower())
            self.assertFalse(out_pdf.exists())
            self.assertFalse(out_md.exists())
            self.assertFalse(out_png.exists())
            self.assertEqual(list(tmp.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
