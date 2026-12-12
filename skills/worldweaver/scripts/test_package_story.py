"""Exercise the authoring handoff using ephemeral, synthetic files only."""
import tempfile
import unittest
from pathlib import Path

from package_story import STAGES, bind, seal
from resolve_book_skill import resolve_binding


class Packages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.book = self.root / "books/test"
        self.fixture(1)

    def fixture(self, version):
        seed = self.book / f"sources/r{version}/brief.md"
        seed.parent.mkdir(parents=True)
        seed.write_text(f"Test input {version}", encoding="utf-8")
        package = self.book / f"skills/v{version}"
        for stage in STAGES:
            name = f"{stage}-test"
            folder = package / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: Test {stage}\n---\n\n[Input](../sources.md)\n",
                encoding="utf-8")
        (package / "sources.md").write_text("Synthetic test input", encoding="utf-8")

    def pack(self, version=1):
        return seal(self.root, "test", version, f"r{version}", [f"sources/r{version}/brief.md"])

    def test_upgrade_preserves_first_run(self):
        self.pack()
        first = bind(self.root, "test", "first")["binding"]
        self.fixture(2)
        self.pack(2)
        second = bind(self.root, "test", "second")["binding"]
        for stage in (*STAGES, "recover"):
            for version, path in enumerate([first, second], 1):
                found = resolve_binding(path, stage, self.root)
                self.assertEqual(found["version"], version)
                self.assertEqual(found["stage"], "write" if stage == "recover" else stage)
                self.assertEqual(len(found["read_paths"]), 2)
        with self.assertRaises(ValueError):
            bind(self.root, "test", "first")
        with self.assertRaises(ValueError):
            self.pack()

    def test_modified_source_blocks_new_run(self):
        self.pack()
        (self.book / "sources/r1/brief.md").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            bind(self.root, "test", "stale")
        self.assertFalse((self.book / "runs/stale").exists())

    def test_invalid_skill_never_activates(self):
        (self.book / "skills/v1/write-test/SKILL.md").write_text("draft", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "frontmatter"):
            self.pack()
        self.assertFalse((self.book / "active-skills.json").exists())

    def test_cross_book_source_rejected(self):
        with self.assertRaises(ValueError):
            seal(self.root, "test", 1, "r1", ["../other/sources/brief.md"])
        with self.assertRaises(ValueError):
            seal(self.root, "test", 1, "r1", ["skills/v1/sources.md"])


if __name__ == "__main__":
    unittest.main()
