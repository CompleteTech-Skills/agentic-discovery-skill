"""Synthetic tests for render_discovery.py CLI, defaults, and PDF delegation."""

import contextlib
import datetime
import importlib.util
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SPEC = importlib.util.spec_from_file_location(
    "render_discovery",
    Path(__file__).resolve().parents[1] / "scripts/render_discovery.py",
)
assert SPEC and SPEC.loader
render_discovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(render_discovery)


class DiscoveryOutputsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "skill"
        (self.root / "references").mkdir(parents=True)
        (self.root / "assets").mkdir(parents=True)
        self.index_path = self.root / "references" / "template-index.json"
        self.catalog_path = self.root / "references" / "discovery-catalog.md"
        self.logo_path = self.root / "assets" / "logo.png"
        self.logo_path.write_bytes(b"synthetic-logo")

        self.templates = [
            {
                "id": "with-subject",
                "stage": "phase_one",
                "type": "brief",
                "subject": "Subject Title",
                "title": "Ignored Title",
            },
            {
                "id": "with-title",
                "stage": "phase_two",
                "type": "plan",
                "title": "Fallback Title",
            },
            {
                "id": "plain-entry",
                "stage": "phase_one",
                "type": "plan",
            },
        ]
        self.index_path.write_text(json.dumps({"templates": self.templates}), encoding="utf-8")
        self.catalog_path.write_text(
            "\n".join(
                [
                    "# Synthetic Catalog",
                    "",
                    "### with-subject",
                    "Hello {name}, unresolved {missing}.",
                    "",
                    "### with-title",
                    "Title body for {owner}.",
                    "",
                    "### plain-entry",
                    "Plain body.",
                ]
            ),
            encoding="utf-8",
        )

        self.pdf_calls: list[tuple[str, dict, Path]] = []
        self.montage_calls: list[tuple[Path, Path]] = []
        fake_render_pdf = types.ModuleType("render_pdf")
        fake_render_pdf.build_pdf = self._record_build_pdf  # type: ignore[attr-defined]
        fake_render_pdf.montage = self._record_montage  # type: ignore[attr-defined]
        self.fake_render_pdf = fake_render_pdf

    def _record_build_pdf(self, md: str, cfg: dict, out_path: Path) -> None:
        self.pdf_calls.append((md, cfg, out_path))

    def _record_montage(self, pdf_path: Path, png_path: Path) -> None:
        self.montage_calls.append((pdf_path, png_path))

    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(render_discovery, "ROOT", self.root),
            mock.patch.object(render_discovery, "CATALOG_MD", self.catalog_path),
            mock.patch.object(render_discovery, "INDEX_JSON", self.index_path),
            mock.patch.dict(sys.modules, {"render_pdf": self.fake_render_pdf}),
            mock.patch.object(sys, "argv", ["render_discovery.py", *argv]),
            mock.patch.object(sys, "path", list(sys.path)),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = render_discovery.main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_list_and_filters(self):
        code, stdout, _ = self._run_cli(["--list"])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout.splitlines(),
            [
                "with-subject\tphase_one\tbrief",
                "with-title\tphase_two\tplan",
                "plain-entry\tphase_one\tplan",
            ],
        )

        code, stdout, _ = self._run_cli(["--list", "--stage", "phase_one"])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout.splitlines(),
            [
                "with-subject\tphase_one\tbrief",
                "plain-entry\tphase_one\tplan",
            ],
        )

        code, stdout, _ = self._run_cli(["--list", "--type", "plan"])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout.splitlines(),
            [
                "with-title\tphase_two\tplan",
                "plain-entry\tphase_one\tplan",
            ],
        )

        code, stdout, _ = self._run_cli(["--list", "--stage", "phase_one", "--type", "plan"])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.splitlines(), ["plain-entry\tphase_one\tplan"])

    def test_unknown_template_returns_exit_code_2(self):
        code, stdout, stderr = self._run_cli(["--template", "missing-id"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("Unknown template: missing-id", stderr)
        self.assertEqual(self.pdf_calls, [])
        self.assertEqual(self.montage_calls, [])

    def test_no_pdf_prints_markdown_and_skips_engine(self):
        code, stdout, _ = self._run_cli(["--template", "with-subject", "--var", "name=Ada", "--no-pdf"])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "Hello Ada, unresolved {missing}.")
        self.assertEqual(self.pdf_calls, [])
        self.assertEqual(self.montage_calls, [])
        self.assertFalse((self.root / "output" / "with-subject.pdf").exists())

    def test_default_output_location_and_metadata_defaults(self):
        today = datetime.date.today().isoformat()
        code, stdout, stderr = self._run_cli(["--template", "with-subject", "--var", "name=Ada"])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), "Hello Ada, unresolved {missing}.")
        expected_pdf = self.root / "output" / "with-subject.pdf"
        self.assertTrue(expected_pdf.parent.is_dir())
        self.assertIn(f"PDF: {expected_pdf}", stderr)

        self.assertEqual(len(self.pdf_calls), 1)
        md, cfg, out_path = self.pdf_calls[0]
        self.assertEqual(md, "Hello Ada, unresolved {missing}.")
        self.assertEqual(out_path, expected_pdf)
        self.assertEqual(cfg["meta"], [("REFERENCE", "WITH-SUBJECT"), ("DATE", today)])
        self.assertEqual(cfg["doc_id"], "WITH-SUBJECT")
        self.assertEqual(cfg["title"], "Subject Title")
        self.assertEqual(cfg["doc_type"], "PHASE ONE")
        self.assertEqual(cfg["eyebrow"], "CompleteTech LLC")
        self.assertEqual(cfg["watermark"], "DEMO DRAFT")
        self.assertEqual(cfg["footer"], "CompleteTech LLC - demonstration artifact")
        self.assertTrue(cfg["cover"])
        self.assertEqual(cfg["logo"], self.logo_path)
        self.assertEqual(self.montage_calls, [])

    def test_title_fallbacks_from_index(self):
        self._run_cli(["--template", "with-title"])
        self._run_cli(["--template", "plain-entry"])
        self.assertEqual(len(self.pdf_calls), 2)
        self.assertEqual(self.pdf_calls[0][1]["title"], "Fallback Title")
        self.assertEqual(self.pdf_calls[0][1]["doc_type"], "PHASE TWO")
        self.assertEqual(self.pdf_calls[1][1]["title"], "Plain Entry")
        self.assertEqual(self.pdf_calls[1][1]["doc_type"], "PHASE ONE")

    def test_explicit_output_and_markdown_out(self):
        out_pdf = self.root / "custom" / "dir" / "out.pdf"
        md_out = self.root / "md" / "out.md"
        code, stdout, _ = self._run_cli(
            [
                "--template",
                "with-subject",
                "--var",
                "name=Grace",
                "--out",
                str(out_pdf),
                "--markdown-out",
                str(md_out),
            ]
        )
        self.assertEqual(code, 0)
        expected_md = "Hello Grace, unresolved {missing}."
        self.assertEqual(stdout.strip(), expected_md)
        self.assertTrue(out_pdf.parent.is_dir())
        self.assertTrue(md_out.is_file())
        self.assertEqual(md_out.read_text(encoding="utf-8"), expected_md)
        self.assertEqual(self.pdf_calls[0][2], out_pdf)

    def test_metadata_overrides_cover_and_watermark(self):
        code, _, _ = self._run_cli(
            [
                "--template",
                "with-subject",
                "--meta",
                "CLIENT = Acme Corp",
                "--meta",
                "REF=DOC-42",
                "--title",
                "Custom Title",
                "--doc-type",
                "BRIEFING",
                "--subtitle",
                "Prepared for <b>Acme</b>",
                "--footer",
                "Custom footer",
                "--no-cover",
                "--watermark",
                "",
            ]
        )
        self.assertEqual(code, 0)
        _, cfg, _ = self.pdf_calls[0]
        self.assertEqual(cfg["meta"], [("CLIENT", "Acme Corp"), ("REF", "DOC-42")])
        self.assertEqual(cfg["doc_id"], "Acme Corp")
        self.assertEqual(cfg["title"], "Custom Title")
        self.assertEqual(cfg["doc_type"], "BRIEFING")
        self.assertEqual(cfg["subtitle"], "Prepared for <b>Acme</b>")
        self.assertEqual(cfg["footer"], "Custom footer")
        self.assertFalse(cfg["cover"])
        self.assertEqual(cfg["watermark"], "")

    def test_empty_doc_type_override_is_preserved(self):
        code, _, _ = self._run_cli(["--template", "with-subject", "--doc-type", ""])
        self.assertEqual(code, 0)
        self.assertEqual(self.pdf_calls[0][1]["doc_type"], "")

    def test_logo_selection_and_fallbacks(self):
        self._run_cli(["--template", "plain-entry"])
        self.assertEqual(self.pdf_calls[-1][1]["logo"], self.logo_path)

        custom_logo = self.root / "alt.png"
        custom_logo.write_bytes(b"alt")
        self._run_cli(["--template", "plain-entry", "--logo", str(custom_logo)])
        self.assertEqual(self.pdf_calls[-1][1]["logo"], custom_logo)

        missing_logo = self.root / "does-not-exist.png"
        self._run_cli(["--template", "plain-entry", "--logo", str(missing_logo)])
        self.assertIsNone(self.pdf_calls[-1][1]["logo"])

        self.logo_path.unlink()
        self._run_cli(["--template", "plain-entry"])
        self.assertIsNone(self.pdf_calls[-1][1]["logo"])

    def test_montage_is_opt_in(self):
        out_pdf = self.root / "custom" / "artifact.pdf"
        png_path = self.root / "preview.png"

        self._run_cli(["--template", "plain-entry", "--out", str(out_pdf)])
        self.assertEqual(self.montage_calls, [])

        self._run_cli(["--template", "plain-entry", "--out", str(out_pdf), "--png", str(png_path)])
        self.assertEqual(self.montage_calls, [(out_pdf, png_path)])

    def test_invalid_var_raises_value_error(self):
        for bad_var in ("no_equals", "=empty_key", "   =whitespace_key"):
            with self.subTest(bad_var=bad_var):
                with self.assertRaises(ValueError):
                    render_discovery.parse_vars([bad_var])
                with self.assertRaises(ValueError):
                    self._run_cli(["--template", "with-subject", "--var", bad_var])


if __name__ == "__main__":
    unittest.main()
