"""Metadata alignment and canonical repository validation tests."""

from __future__ import annotations

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validate_quality", REPO_ROOT / "scripts" / "validate_quality.py")
assert SPEC and SPEC.loader
vq = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vq)

SKILL_NAME = "agentic-discovery-skill"
CANONICAL_REPO = "CompleteTech-Skills/agentic-discovery-skill"
CANONICAL_HOMEPAGE = f"https://github.com/{CANONICAL_REPO}"
CANONICAL_CLONE_URL = f"{CANONICAL_HOMEPAGE}.git"
CANONICAL_LIBRARY_URL = (
    "https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md"
)


def _skill_md_with_homepage(homepage: object, name: str = SKILL_NAME) -> str:
    if homepage is None:
        homepage_line = "    homepage: null"
    else:
        homepage_line = f"    homepage: {json.dumps(homepage)}"
    return f"""---
name: {name}
description: Synthetic skill for repository metadata validation tests.
version: 1.0.3
metadata:
  openclaw:
    skillKey: {name}
{homepage_line}
    requires:
      bins:
        - python3
---

# Discovery Metadata Test
"""


class DiscoveryMetadataTests(unittest.TestCase):
    def test_metadata_files_agree_on_canonical_repository(self) -> None:
        manifest = json.loads((REPO_ROOT / "skill-package.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["skill_name"], SKILL_NAME)
        self.assertEqual(manifest["repository"], CANONICAL_REPO)

        skill_frontmatter = vq.frontmatter()
        self.assertEqual(skill_frontmatter["name"], SKILL_NAME)
        self.assertEqual(skill_frontmatter["version"], "1.0.3")
        openclaw = skill_frontmatter["metadata"]["openclaw"]
        self.assertEqual(openclaw["skillKey"], SKILL_NAME)
        self.assertEqual(openclaw["homepage"], CANONICAL_HOMEPAGE)

        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"- Homepage: {CANONICAL_HOMEPAGE}", readme)
        self.assertIn(f"[Skill library]({CANONICAL_LIBRARY_URL})", readme)

        onboarding = (REPO_ROOT / "ONBOARDING.md").read_text(encoding="utf-8")
        self.assertIn(f"[Skill library]({CANONICAL_LIBRARY_URL})", onboarding)
        self.assertIn(f"git clone {CANONICAL_CLONE_URL} {SKILL_NAME}", onboarding)
        self.assertNotIn("CompleteTech-LLC/", onboarding)
        self.assertNotIn("CompleteTech-LLC/", readme)

    def test_referenced_local_paths_in_skill_md_exist(self) -> None:
        skill_text = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
        paths = set(re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", skill_text))
        self.assertTrue(paths)
        for rel in sorted(paths):
            with self.subTest(path=rel):
                target = REPO_ROOT / rel
                if rel.endswith("/"):
                    self.assertTrue(target.is_dir(), f"Missing local directory referenced in SKILL.md: {rel}")
                else:
                    self.assertTrue(target.is_file(), f"Missing local file referenced in SKILL.md: {rel}")

    def test_canonical_homepage_accepted_by_quality_validator(self) -> None:
        self._assert_homepage_accepted(CANONICAL_HOMEPAGE)

    def test_non_canonical_homepages_rejected_by_quality_validator(self) -> None:
        bad_homepages = [
            ("missing", None),
            ("empty", ""),
            ("non_string", 123),
            ("http_scheme", f"http://github.com/{CANONICAL_REPO}"),
            ("wrong_host", f"https://example.com/{CANONICAL_REPO}"),
            ("gitlab_host", f"https://gitlab.com/{CANONICAL_REPO}"),
            ("old_owner", f"https://github.com/CompleteTech-LLC/{SKILL_NAME}"),
            ("other_owner", f"https://github.com/Other-Org/{SKILL_NAME}"),
            ("other_repo", "https://github.com/CompleteTech-Skills/other-skill"),
            ("trailing_slash", f"{CANONICAL_HOMEPAGE}/"),
            ("git_suffix", f"{CANONICAL_HOMEPAGE}.git"),
            ("extra_path", f"{CANONICAL_HOMEPAGE}/tree/main"),
            ("query_string", f"{CANONICAL_HOMEPAGE}?tab=readme"),
            ("fragment", f"{CANONICAL_HOMEPAGE}#readme"),
            ("userinfo", f"https://user@github.com/{CANONICAL_REPO}"),
        ]
        for label, homepage in bad_homepages:
            with self.subTest(case=label, homepage=homepage):
                with self.assertRaisesRegex(RuntimeError, "metadata.openclaw.homepage must equal"):
                    self._run_bundle_validation(homepage)

    def _assert_homepage_accepted(self, homepage: str) -> None:
        self._run_bundle_validation(homepage)

    def _run_bundle_validation(self, homepage: object) -> None:
        repo_ignore = (REPO_ROOT / ".clawhubignore").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "checkout"
            root.mkdir()
            (root / "SKILL.md").write_text(_skill_md_with_homepage(homepage), encoding="utf-8")
            (root / "CLAW_HUB_PUBLISHING.md").write_text("# Publishing\n", encoding="utf-8")
            (root / ".clawhubignore").write_text(repo_ignore, encoding="utf-8")
            with mock.patch.object(vq, "ROOT", root):
                vq.validate_clawhub_bundle()


if __name__ == "__main__":
    unittest.main()
