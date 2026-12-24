"""Skill tree gates for DataKnifeAI/agent-skills (stdlib unittest)."""

from __future__ import annotations

import py_compile
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

TOKEN_RE = re.compile(
    r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|glpat-[A-Za-z0-9_-]{20,}"
)
MACHINE_RE = re.compile(r"/home/lee|/mnt/game2")


def _skill_dirs() -> list[Path]:
    return sorted(p for p in SKILLS.iterdir() if p.is_dir())


def _text_files(skill: Path) -> list[Path]:
    out: list[Path] = []
    for p in skill.rglob("*"):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix in {".pyc", ".jpg", ".png", ".gif"}:
            continue
        out.append(p)
    return out


class SkillTreeTests(unittest.TestCase):
    def test_each_skill_has_frontmatter(self) -> None:
        dirs = _skill_dirs()
        self.assertGreater(len(dirs), 0)
        for skill in dirs:
            path = skill / "SKILL.md"
            self.assertTrue(path.is_file(), msg=f"missing {path.relative_to(ROOT)}")
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), msg=path.name)
            end = text.find("\n---\n", 4)
            self.assertNotEqual(end, -1, msg=f"unclosed frontmatter in {path}")
            fm = text[4:end]
            self.assertRegex(fm, r"(?m)^name:\s+\S+", msg=path.name)
            self.assertRegex(fm, r"(?m)^description:\s", msg=path.name)

    def test_no_workstation_paths_or_live_tokens(self) -> None:
        hits: list[str] = []
        for skill in _skill_dirs():
            for path in _text_files(skill):
                body = path.read_text(encoding="utf-8", errors="replace")
                rel = path.relative_to(ROOT)
                if MACHINE_RE.search(body):
                    hits.append(f"{rel}: workstation path")
                if TOKEN_RE.search(body):
                    hits.append(f"{rel}: token-shaped secret")
        self.assertEqual(hits, [])

    def test_python_and_shell_parse(self) -> None:
        for skill in _skill_dirs():
            for path in _text_files(skill):
                if path.suffix == ".py":
                    py_compile.compile(str(path), doraise=True)
                if path.suffix == ".sh":
                    subprocess.check_call(["bash", "-n", str(path)])

    def test_make_validate(self) -> None:
        subprocess.check_call(["make", "validate"], cwd=ROOT)


if __name__ == "__main__":
    unittest.main()
