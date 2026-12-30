from __future__ import annotations

import io
import socket
import sys
import tempfile
import unittest
import urllib.request
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from reportlab.lib.utils import open_for_read as real_open_for_read
from reportlab.platypus import Paragraph, Table

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import render_discovery  # noqa: E402
import render_pdf  # noqa: E402

REMOTE_IMG = '<img src="https://example.invalid/probe.png"/>'
FILE_IMG = '<img src="file:///etc/hosts"/>'


def _block_network(*args, **kwargs):
    raise AssertionError(f"Unexpected network access: args={args!r}, kwargs={kwargs!r}")


@contextmanager
def blocked_resources(allowed_paths: set[Path] | None = None):
    allowed = {p.resolve() for p in (allowed_paths or set())}
    opened_paths: list[Path] = []

    def guarded_open_for_read(name, mode="b"):
        if isinstance(name, (str, Path)):
            raw = str(name)
            if "://" in raw:
                raise AssertionError(f"Unexpected remote/URI resource read: {raw!r}")
            candidate = Path(raw).resolve()
            if candidate in allowed:
                opened_paths.append(candidate)
                return real_open_for_read(name, mode)
        raise AssertionError(f"Unexpected resource read: {name!r}")

    with (
        mock.patch("reportlab.lib.utils.open_for_read", side_effect=guarded_open_for_read),
        mock.patch.object(urllib.request, "urlopen", side_effect=_block_network),
        mock.patch.object(socket, "create_connection", side_effect=_block_network),
        mock.patch.object(socket.socket, "connect", side_effect=_block_network),
    ):
        yield opened_paths


def _iter_paragraphs(flowables):
    for item in flowables:
        if isinstance(item, Paragraph):
            yield item
        elif isinstance(item, Table):
            for row in item._cellvalues:
                for cell in row:
                    if isinstance(cell, list):
                        yield from _iter_paragraphs(cell)
                    elif isinstance(cell, Paragraph):
                        yield cell


def _paragraph_plain_text(para: Paragraph) -> str:
    return para.getPlainText()


def _base_cfg(**overrides):
    cfg = {
        "logo": None,
        "title": "Synthetic Discovery Brief",
        "eyebrow": "Example Co.",
        "doc_type": "DISCOVERY",
        "subtitle": "Prepared for <b>Northwind Trading Co.</b>",
        "meta": [("REFERENCE", "DISC-2026-0001"), ("DATE", "2026-05-15")],
        "doc_id": "DISC-2026-0001",
        "watermark": "DEMO DRAFT",
        "footer": "Example Co. - synthetic test artifact",
        "disclaimer": "Synthetic demonstration text.",
        "cover": True,
    }
    cfg.update(overrides)
    return cfg


class PdfLocalInputsTests(unittest.TestCase):
    def _build_cover_story(self, cfg):
        pal = render_pdf.palette()
        styles = render_pdf.make_styles(pal)
        return render_pdf.cover_flowables(cfg, styles, 500.0, pal)

    def test_cover_fields_block_external_and_uri_resources(self):
        cases = {
            "eyebrow": f"Org {REMOTE_IMG} {FILE_IMG}",
            "doc_type": f"Type {REMOTE_IMG}",
            "title": f"Brief {REMOTE_IMG}",
            "subtitle": f"For {REMOTE_IMG} <b>Northwind</b>",
            "disclaimer": f"Note {REMOTE_IMG} {FILE_IMG}",
            "meta_label": f"KEY {REMOTE_IMG}",
            "meta_value": f"VAL {REMOTE_IMG} {FILE_IMG}",
        }
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for name, payload in cases.items():
                with self.subTest(field=name):
                    overrides = {}
                    if name == "meta_label":
                        overrides["meta"] = [(payload, "DISC-1")]
                    elif name == "meta_value":
                        overrides["meta"] = [("REF", payload)]
                    else:
                        overrides[name] = payload
                    cfg = _base_cfg(**overrides)
                    out_pdf = tmp_path / f"{name}.pdf"
                    with blocked_resources():
                        render_pdf.build_pdf("# Heading\n\nBody text.", cfg, out_pdf)
                    self.assertTrue(out_pdf.exists())
                    self.assertGreater(out_pdf.stat().st_size, 0)

    def test_markdown_blocks_external_and_uri_resources(self):
        md = "\n".join([
            f"# Title {REMOTE_IMG}",
            f"## 1. Section {REMOTE_IMG}",
            f"### Sub {FILE_IMG}",
            f"Body paragraph with {REMOTE_IMG} and <a href=\"https://example.invalid\">link</a>.",
            f"- Bullet {REMOTE_IMG} and <link href=\"https://example.invalid\">ref</link>",
            f"> Callout {REMOTE_IMG}",
            f"| Col {REMOTE_IMG} | Notes |",
            "| --- | --- |",
            f"| Cell {FILE_IMG} | R&D <alpha> |",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            out_pdf = Path(tmp) / "md.pdf"
            with blocked_resources():
                render_pdf.build_pdf(md, _base_cfg(), out_pdf)
            self.assertTrue(out_pdf.exists())
            self.assertGreater(out_pdf.stat().st_size, 0)

    def test_ordinary_ampersands_and_angle_brackets_survive_in_cover_and_metadata(self):
        cfg = _base_cfg(
            eyebrow="R&D <Alpha>",
            doc_type="Scope & Risk <Draft>",
            title="Ops & Support <v2>",
            subtitle="Prepared for <b>A & B <Co.></b>",
            meta=[("TEAM & UNIT", "R&D <1>")],
            disclaimer="Terms & Conditions <draft> apply.",
        )
        with blocked_resources():
            story = self._build_cover_story(cfg)
        texts = [_paragraph_plain_text(p) for p in _iter_paragraphs(story)]
        joined = "\n".join(texts)
        for expected in (
            "R&D <ALPHA>",
            "SCOPE & RISK <DRAFT>",
            "Ops & Support <v2>",
            "Prepared for A & B <Co.>",
            "TEAM & UNIT",
            "R&D <1>",
            "Terms & Conditions <draft> apply.",
        ):
            self.assertIn(expected, joined)

    def test_documented_bold_subtitle_renders_bold_and_escapes_other_markup(self):
        cfg = _base_cfg(
            subtitle=f"Prepared for <b>Northwind & Co.</b> with {REMOTE_IMG} <b attr=\"x\">raw</b>",
        )
        with blocked_resources():
            story = self._build_cover_story(cfg)
        subtitle_para = next(
            p for p in _iter_paragraphs(story)
            if p.style.name == "CoverSubtitle"
        )
        self.assertEqual(
            _paragraph_plain_text(subtitle_para),
            f"Prepared for Northwind & Co. with {REMOTE_IMG} <b attr=\"x\">raw</b>",
        )
        bold_fragments = [
            frag.text
            for frag in subtitle_para.frags
            if "Bold" in (frag.fontName or "")
        ]
        self.assertIn("Northwind & Co.", "".join(bold_fragments))
        non_bold_fragments = [
            frag.text
            for frag in subtitle_para.frags
            if "Bold" not in (frag.fontName or "")
        ]
        self.assertIn(REMOTE_IMG, "".join(non_bold_fragments))

    def test_subtitle_unmatched_bold_tags_do_not_fail(self):
        for subtitle in ("Prepared for <b>Unclosed", "Prepared for Stray</b>", "<b>One</b> and <b>Two</b>"):
            with self.subTest(subtitle=subtitle):
                with blocked_resources():
                    story = self._build_cover_story(_base_cfg(subtitle=subtitle))
                subtitle_para = next(
                    p for p in _iter_paragraphs(story)
                    if p.style.name == "CoverSubtitle"
                )
                self.assertTrue(_paragraph_plain_text(subtitle_para))

    def test_explicit_local_logo_is_loaded_while_remote_text_is_blocked(self):
        logo_path = ROOT / "assets" / "logo.png"
        self.assertTrue(logo_path.exists())
        cfg = _base_cfg(
            logo=logo_path.resolve(),
            title=f"Logo Check {REMOTE_IMG}",
            subtitle=f"Prepared for <b>Northwind</b> {REMOTE_IMG}",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out_pdf = Path(tmp) / "with_logo.pdf"
            with blocked_resources(allowed_paths={logo_path}) as opened:
                render_pdf.build_pdf("Body with R&D <notes>.", cfg, out_pdf)
            self.assertTrue(out_pdf.exists())
            self.assertGreater(out_pdf.stat().st_size, 0)
            self.assertIn(logo_path.resolve(), opened)

    def test_render_pdf_cli_entrypoint_blocks_external_resources(self):
        logo_path = ROOT / "assets" / "logo.png"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            md_path = tmp_path / "input.md"
            out_pdf = tmp_path / "cli_pdf.pdf"
            md_path.write_text(f"# Brief {REMOTE_IMG}\n\nCheck A & B < C.\n", encoding="utf-8")
            argv = [
                "render_pdf.py",
                "--markdown", str(md_path),
                "--out", str(out_pdf),
                "--logo", str(logo_path),
                "--eyebrow", f"Org {REMOTE_IMG}",
                "--doc-type", f"Type {REMOTE_IMG}",
                "--title", f"Title {REMOTE_IMG}",
                "--subtitle", f"Prepared for <b>Northwind</b> {REMOTE_IMG}",
                "--meta", f"KEY {REMOTE_IMG}=VAL {REMOTE_IMG}",
                "--disclaimer", f"Note {REMOTE_IMG}",
            ]
            with (
                blocked_resources(allowed_paths={logo_path}) as opened,
                mock.patch.object(sys, "argv", argv),
                redirect_stdout(io.StringIO()),
                redirect_stderr(io.StringIO()),
            ):
                rc = render_pdf.main()
            self.assertEqual(rc, 0)
            self.assertTrue(out_pdf.exists())
            self.assertGreater(out_pdf.stat().st_size, 0)
            self.assertIn(logo_path.resolve(), opened)

    def test_render_discovery_cli_entrypoint_blocks_external_resources(self):
        logo_path = ROOT / "assets" / "logo.png"
        with tempfile.TemporaryDirectory() as tmp:
            out_pdf = Path(tmp) / "cli_discovery.pdf"
            argv = [
                "render_discovery.py",
                "--template", "quick-qualification-checklist",
                "--out", str(out_pdf),
                "--logo", str(logo_path),
                "--title", f"Title {REMOTE_IMG}",
                "--doc-type", f"Stage {REMOTE_IMG}",
                "--subtitle", f"Prepared for <b>Northwind</b> {REMOTE_IMG}",
                "--meta", f"KEY {REMOTE_IMG}=VAL {REMOTE_IMG}",
                "--var", f"client_name=Northwind & Co. {REMOTE_IMG}",
                "--var", "workflow=support triage <pilot>",
            ]
            with (
                blocked_resources(allowed_paths={logo_path}) as opened,
                mock.patch.object(sys, "argv", argv),
                redirect_stdout(io.StringIO()),
                redirect_stderr(io.StringIO()),
            ):
                rc = render_discovery.main()
            self.assertEqual(rc, 0)
            self.assertTrue(out_pdf.exists())
            self.assertGreater(out_pdf.stat().st_size, 0)
            self.assertIn(logo_path.resolve(), opened)


if __name__ == "__main__":
    unittest.main()
