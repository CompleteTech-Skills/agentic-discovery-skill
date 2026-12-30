"""Privacy and protective-exclusion regressions for scripts/validate_quality.py."""

from __future__ import annotations

import configparser
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_quality", REPO_ROOT / "scripts" / "validate_quality.py")
assert SPEC and SPEC.loader
vq = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vq)

VALID_SKILL_MD = """---
name: demo-skill
description: Synthetic skill for privacy validation tests.
version: 1.0.0
metadata:
  openclaw:
    skillKey: demo-skill
    homepage: https://github.com/CompleteTech-Skills/demo-skill
    requires:
      bins:
        - python3
---

# Demo Skill
"""


def write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class QualityPrivacyTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "checkout"
        self.root.mkdir()
        self.repo_ignore = (REPO_ROOT / ".clawhubignore").read_text(encoding="utf-8")
        write_text(self.root / "SKILL.md", VALID_SKILL_MD)
        write_text(self.root / "CLAW_HUB_PUBLISHING.md", "# Publishing\n")
        write_text(self.root / ".clawhubignore", self.repo_ignore)

    def _patch_root(self):
        return mock.patch.object(vq, "ROOT", self.root)

    def test_sensitive_structured_files_stay_unread_including_nested(self) -> None:
        sensitive = [
            write_text(self.root / "secrets.json", "{malformed"),
            write_text(self.root / "app_secret.ini", "[broken"),
            write_text(self.root / "db_local.ini", "[broken"),
            write_text(self.root / ".env.json", "{malformed"),
            write_text(self.root / ".env.ini", "[broken"),
            write_text(self.root / ".env.yaml", ": [broken"),
            write_text(self.root / "nested" / "sub" / "secrets.json", "{malformed"),
            write_text(self.root / "nested" / "sub" / "service_secret.ini", "[broken"),
            write_text(self.root / "nested" / "sub" / "service_local.ini", "[broken"),
            write_text(self.root / "nested" / "sub" / ".env.local.json", "{malformed"),
        ]
        ordinary = [
            write_text(self.root / "config.json", '{"ok": true}\n'),
            write_text(self.root / "nested" / "ordinary.ini", "[section]\nkey = value\n"),
            write_text(self.root / "nested" / "ordinary.yaml", "ok: true\n"),
        ]
        sensitive_resolved = {p.resolve() for p in sensitive}
        ordinary_resolved = {p.resolve() for p in ordinary}
        read_paths: set[Path] = set()

        orig_read_text = Path.read_text
        orig_open = Path.open

        def guarded_read_text(path: Path, *args, **kwargs):
            resolved = path.resolve()
            if resolved in sensitive_resolved:
                raise AssertionError(f"sensitive file was read via read_text: {path}")
            read_paths.add(resolved)
            return orig_read_text(path, *args, **kwargs)

        def guarded_open(path: Path, *args, **kwargs):
            resolved = path.resolve()
            if resolved in sensitive_resolved:
                raise AssertionError(f"sensitive file was opened: {path}")
            read_paths.add(resolved)
            return orig_open(path, *args, **kwargs)

        with (
            self._patch_root(),
            mock.patch.object(Path, "read_text", guarded_read_text),
            mock.patch.object(Path, "open", guarded_open),
        ):
            vq.parse_structured_files()

        self.assertTrue(ordinary_resolved.issubset(read_paths))
        self.assertTrue(sensitive_resolved.isdisjoint(read_paths))

    def test_malformed_ordinary_configuration_still_fails(self) -> None:
        with self.subTest(kind="root-json"):
            bad = write_text(self.root / "config.json", "{not-json")
            with self._patch_root(), self.assertRaises(json.JSONDecodeError):
                vq.parse_structured_files()
            bad.unlink()

        with self.subTest(kind="nested-ini"):
            bad = write_text(self.root / "nested" / "app.ini", "not a valid ini line\n")
            with self._patch_root(), self.assertRaises(configparser.Error):
                vq.parse_structured_files()
            bad.unlink()

        with self.subTest(kind="ignored-dir-ordinary-json"):
            bad = write_text(self.root / "output" / "report.json", "{not-json")
            with self._patch_root(), self.assertRaises(json.JSONDecodeError):
                vq.parse_structured_files()
            bad.unlink()

    def test_excluded_files_and_binary_logos_stay_out_of_candidates(self) -> None:
        excluded = [
            write_text(self.root / ".env", "KEY=synthetic\n"),
            write_text(self.root / ".env.local", "KEY=synthetic\n"),
            write_text(self.root / "secrets.json", "{}\n"),
            write_text(self.root / "nested" / "secrets.json", "{}\n"),
            write_text(self.root / "nested" / "app_secret.ini", "[a]\nb=c\n"),
            write_text(self.root / "nested" / "db_local.ini", "[a]\nb=c\n"),
            self._write_bytes(self.root / "assets" / "logo.png", b"\x89PNG\r\n\x1a\n"),
        ]
        included = [
            self.root / "SKILL.md",
            write_text(self.root / "nested" / "ordinary.json", "{}\n"),
            write_text(self.root / "nested" / "ordinary.ini", "[a]\nb=c\n"),
        ]
        with self._patch_root():
            patterns = vq.ignore_patterns()
            candidates = {p.relative_to(self.root).as_posix() for p in vq.publish_candidate_files(patterns)}

        for path in excluded:
            rel = path.relative_to(self.root).as_posix()
            self.assertNotIn(rel, candidates)
        for path in included:
            rel = path.relative_to(self.root).as_posix()
            self.assertIn(rel, candidates)

    def test_missing_protection_pattern_fails_bundle_validation(self) -> None:
        required_checks = (*vq.SENSITIVE_CONFIG_PATTERNS, "*.png")
        for pattern in required_checks:
            with self.subTest(pattern=pattern):
                lines = [
                    line
                    for line in self.repo_ignore.splitlines()
                    if line.strip() != pattern
                ]
                write_text(self.root / ".clawhubignore", "\n".join(lines) + "\n")
                with self._patch_root(), self.assertRaisesRegex(RuntimeError, "missing required pattern"):
                    vq.validate_clawhub_bundle()

    def test_missing_clawhubignore_fails_in_git_checkout(self) -> None:
        (self.root / ".git").mkdir()
        (self.root / ".clawhubignore").unlink()
        with self._patch_root(), self.assertRaisesRegex(RuntimeError, r"\.clawhubignore is required"):
            vq.validate_clawhub_bundle()

    def test_installed_fallback_excludes_sensitive_files_and_binary_logos(self) -> None:
        (self.root / ".clawhubignore").unlink()
        excluded = [
            write_text(self.root / ".env", "KEY=synthetic\n"),
            write_text(self.root / ".env.local", "KEY=synthetic\n"),
            write_text(self.root / "secrets.json", "{}\n"),
            write_text(self.root / "nested" / "app_secret.ini", "[a]\nb=c\n"),
            write_text(self.root / "nested" / "db_local.ini", "[a]\nb=c\n"),
            self._write_bytes(self.root / "assets" / "logo.png", b"\x89PNG\r\n\x1a\n"),
        ]
        with self._patch_root():
            patterns = vq.ignore_patterns()
            candidates = {p.relative_to(self.root).as_posix() for p in vq.publish_candidate_files(patterns)}
            vq.validate_clawhub_bundle()

        for path in excluded:
            self.assertNotIn(path.relative_to(self.root).as_posix(), candidates)

    @staticmethod
    def _write_bytes(path: Path, data: bytes) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path


if __name__ == "__main__":
    unittest.main()
