"""Unit and rendering tests for scripts/render_pdf.py using synthetic Markdown."""
import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HAS_REPORTLAB = importlib.util.find_spec("reportlab") is not None
HAS_PREVIEW_DEPS = (
    importlib.util.find_spec("pypdfium2") is not None
    and importlib.util.find_spec("PIL") is not None
)

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts/render_pdf.py"
render_pdf = None
if HAS_REPORTLAB:
    SPEC = importlib.util.spec_from_file_location("render_pdf", SCRIPT_PATH)
    assert SPEC and SPEC.loader
    render_pdf = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(render_pdf)

    from reportlab.lib import colors
    from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, Table


SAMPLE_MD = """# Synthetic Proposal

## 1. Scope

First line with trailing spaces  
Second line with **bold text** and __more bold__.

### Details

- Alpha item
- Beta item with **emphasis**

| Field | Value | Notes |
| --- | --- | --- |
| Owner | Northwind | Primary |
| Status | Draft | Review |

> Callout note with **important** context.

[PAGE_BREAK]

## Plain Heading

Closing paragraph on page two.
"""


def sample_cfg(cover: bool = True, watermark: str = "DEMO DRAFT") -> dict[str, object]:
    return {
        "logo": None,
        "title": "Synthetic Document",
        "eyebrow": "CompleteTech LLC",
        "doc_type": "PROPOSAL",
        "subtitle": "Prepared for <b>Example Corp</b>",
        "meta": [
            ("DOCUMENT NO.", "DOC-001"),
            ("DATE", "2026-01-15"),
            ("OWNER", "Team Alpha"),
        ],
        "doc_id": "DOC-001",
        "watermark": watermark,
        "footer": "CompleteTech LLC - Synthetic test footer",
        "disclaimer": "Synthetic test artifact.",
        "cover": cover,
    }


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is not installed")
class RenderPdfUnitTests(unittest.TestCase):
    def setUp(self):
        assert render_pdf is not None
        self.pal = render_pdf.palette()
        self.styles = render_pdf.make_styles(self.pal)
        self.available = 500.0

    def test_hex_color_valid_and_fallback(self):
        assert render_pdf is not None
        self.assertEqual(render_pdf.hex_color("#123456", "#000000"), colors.HexColor("#123456"))
        self.assertEqual(render_pdf.hex_color("not-a-color", "#1E3A8A"), colors.HexColor("#1E3A8A"))
        self.assertEqual(render_pdf.hex_color(None, "#1E3A8A"), colors.HexColor("#1E3A8A"))

    def test_inline_markup_escapes_html_preserves_br_and_bold(self):
        assert render_pdf is not None
        raw = "A < B & C > D<br/>**strong** and __also strong__"
        result = render_pdf.inline_markup(raw)
        self.assertEqual(
            result,
            "A &lt; B &amp; C &gt; D<br/><b>strong</b> and <b>also strong</b>",
        )

    def test_numbered_heading_markup(self):
        assert render_pdf is not None
        numbered = render_pdf.numbered_heading_markup("1. Scope & Goals", self.pal)
        self.assertIn(">01</font>", numbered)
        self.assertIn("Scope &amp; Goals", numbered)
        plain = render_pdf.numbered_heading_markup("Plain Heading", self.pal)
        self.assertEqual(plain, "Plain Heading")

    def test_parse_table_rows_skips_separator(self):
        assert render_pdf is not None
        lines = [
            "| Key | Value |",
            "| :--- | ---: |",
            "| A | 1 |",
            "| B | 2 |",
        ]
        rows = render_pdf.parse_table_rows(lines)
        self.assertEqual(rows, [["Key", "Value"], ["A", "1"], ["B", "2"]])

    def test_col_widths(self):
        assert render_pdf is not None
        self.assertEqual(render_pdf.col_widths([["Only"]], 300.0), [300.0])
        two = render_pdf.col_widths([["A", "B"]], 100.0)
        self.assertAlmostEqual(two[0], 34.0)
        self.assertAlmostEqual(two[1], 66.0)
        three = render_pdf.col_widths([["A", "B", "C"]], 300.0)
        self.assertEqual(three, [100.0, 100.0, 100.0])

    def test_markdown_to_story_flowables(self):
        assert render_pdf is not None
        story = render_pdf.markdown_to_story(SAMPLE_MD, self.styles, self.available, self.pal)

        paragraphs = [f for f in story if isinstance(f, Paragraph)]
        self.assertTrue(any("Synthetic Proposal" in p.text for p in paragraphs))
        self.assertTrue(any(">01</font>" in p.text and "Scope" in p.text for p in paragraphs))
        self.assertTrue(any("Details" in p.text for p in paragraphs))
        self.assertTrue(any("Plain Heading" in p.text for p in paragraphs))
        self.assertTrue(
            any(
                "<br/>" in p.text and "<b>bold text</b>" in p.text and "<b>more bold</b>" in p.text
                for p in paragraphs
            )
        )

        lists = [f for f in story if isinstance(f, ListFlowable)]
        self.assertEqual(len(lists), 1)
        items = [it for it in lists[0]._flowables if isinstance(it, ListItem)]
        self.assertEqual(len(items), 2)
        self.assertIn("Alpha item", items[0]._flowables[0].text)
        self.assertIn("<b>emphasis</b>", items[1]._flowables[0].text)

        tables = [f for f in story if isinstance(f, Table)]
        self.assertEqual(len(tables), 2)
        md_table, callout_table = tables
        self.assertEqual(len(md_table._cellvalues), 3)
        self.assertEqual(len(md_table._cellvalues[0]), 3)
        self.assertEqual(md_table._cellvalues[0][0].style.name, "TableHeader")
        self.assertEqual(md_table._cellvalues[1][0].style.name, "TableCell")
        self.assertEqual([c.text for c in md_table._cellvalues[0]], ["Field", "Value", "Notes"])
        self.assertEqual([c.text for c in md_table._cellvalues[1]], ["Owner", "Northwind", "Primary"])
        self.assertEqual([c.text for c in md_table._cellvalues[2]], ["Status", "Draft", "Review"])

        callout_para = callout_table._cellvalues[0][0]
        self.assertIsInstance(callout_para, Paragraph)
        self.assertIn("Callout note", callout_para.text)
        self.assertIn("<b>important</b>", callout_para.text)

        break_indices = [idx for idx, f in enumerate(story) if isinstance(f, PageBreak)]
        self.assertEqual(len(break_indices), 1)
        self.assertGreater(break_indices[0], 0)
        self.assertIsInstance(story[break_indices[0] + 1], Paragraph)
        self.assertIn("Plain Heading", story[break_indices[0] + 1].text)


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is not installed")
class RenderPdfBuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def assert_valid_pdf(self, path: Path) -> None:
        self.assertTrue(path.is_file())
        data = path.read_bytes()
        self.assertGreater(len(data), 0)
        self.assertTrue(data.startswith(b"%PDF-"))

    def test_build_pdf_with_cover(self):
        assert render_pdf is not None
        out_pdf = self.root / "with_cover.pdf"
        render_pdf.build_pdf(SAMPLE_MD, sample_cfg(cover=True), out_pdf)
        self.assert_valid_pdf(out_pdf)

    def test_build_pdf_without_cover_or_watermark(self):
        assert render_pdf is not None
        out_pdf = self.root / "no_cover.pdf"
        render_pdf.build_pdf(SAMPLE_MD, sample_cfg(cover=False, watermark=""), out_pdf)
        self.assert_valid_pdf(out_pdf)

    def test_main_cli_no_cover(self):
        assert render_pdf is not None
        md_path = self.root / "input.md"
        out_pdf = self.root / "cli_out.pdf"
        md_path.write_text("# CLI Test\n\nBody text.\n", encoding="utf-8")
        argv = [
            "render_pdf.py",
            "--markdown",
            str(md_path),
            "--out",
            str(out_pdf),
            "--no-cover",
            "--title",
            "CLI Title",
            "--meta",
            "DOC=CLI-01",
            "--watermark",
            "",
        ]
        stdout = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(stdout):
            rc = render_pdf.main()
        self.assertEqual(rc, 0)
        self.assert_valid_pdf(out_pdf)
        self.assertIn(str(out_pdf.resolve()), stdout.getvalue())


@unittest.skipUnless(
    HAS_REPORTLAB and HAS_PREVIEW_DEPS,
    "reportlab, pypdfium2, and Pillow are required for preview/montage tests",
)
class RenderPdfMontageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _check_montage(self, pdf_path: Path, png_path: Path, expected_pages: int, cols: int, rows: int) -> None:
        import pypdfium2 as pdfium
        from PIL import Image

        assert render_pdf is not None
        doc = pdfium.PdfDocument(str(pdf_path))
        self.assertEqual(len(doc), expected_pages)
        pw, ph = doc[0].render(scale=1.0).to_pil().size

        with contextlib.redirect_stdout(io.StringIO()):
            render_pdf.montage(pdf_path, png_path, scale=1.0)

        self.assertTrue(png_path.is_file())
        with Image.open(png_path) as img:
            self.assertEqual(img.format, "PNG")
            self.assertEqual(img.mode, "RGB")
            bw = 1
            gutter = 26
            expected_w = gutter + cols * (pw + 2 * bw + gutter)
            expected_h = gutter + rows * (ph + 2 * bw + gutter)
            self.assertEqual(img.size, (expected_w, expected_h))

    def test_montage_one_two_and_three_pages(self):
        assert render_pdf is not None
        pdf_one = self.root / "one.pdf"
        render_pdf.build_pdf("# Single Page\n\nHello.\n", sample_cfg(cover=False), pdf_one)
        self._check_montage(pdf_one, self.root / "one.png", expected_pages=1, cols=1, rows=1)

        pdf_two = self.root / "two.pdf"
        render_pdf.build_pdf(SAMPLE_MD, sample_cfg(cover=False), pdf_two)
        self._check_montage(pdf_two, self.root / "two.png", expected_pages=2, cols=2, rows=1)

        pdf_three = self.root / "three.pdf"
        render_pdf.build_pdf(SAMPLE_MD, sample_cfg(cover=True), pdf_three)
        self._check_montage(pdf_three, self.root / "three.png", expected_pages=3, cols=2, rows=2)


if __name__ == "__main__":
    unittest.main()
