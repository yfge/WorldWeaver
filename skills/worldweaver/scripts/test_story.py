"""Run with python3 -B -m unittest discover -s skills/worldweaver/scripts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from assemble_local import assemble, digest
from continuity import audit, context, read_notes

HERE = Path(__file__).resolve().parent


def note(key, kind, chapter, quote, **kwargs):
    return dict(id=key, kind=kind, chapter=chapter, quote=quote, summary=key, **kwargs)


class Continuity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.chapters = Path(tmp.name)
        (self.chapters / "0001.md").write_text("# One\n开门。\n看见信。\n藏好信。\n", encoding="utf-8")
        (self.chapters / "0002.md").write_text("# Two\n她留下了钥匙。\n她还了信。\n", encoding="utf-8")
        self.know = note("saw", "know", 1, "看见信", who="阿青")
        self.use = note("hide", "use", 1, "藏好信", who="阿青", ref="saw")

    def test_same_chapter_order(self):
        self.assertEqual(audit(self.chapters, [self.use, self.know])["uses_checked"], 1)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            audit(self.chapters, [self.know, dict(self.use, quote="开门")])

    def test_flashback_uses_original_scene_cutoff(self):
        scene = note("entry", "scene", 1, "开门")
        recall = note("recall", "use", 2, "她还了信", who="阿青", ref="saw")
        with self.assertRaisesRegex(ValueError, "unavailable at entry"):
            audit(self.chapters, [scene, self.know, dict(recall, kind="recall", at="entry")])
        self.assertEqual(audit(self.chapters, [scene, self.know, recall])["uses_checked"], 1)
        later = note("exit", "world", 1, "藏好信")
        audit(self.chapters, [later, self.know, dict(recall, kind="recall", at="exit")])

    def test_recall_requires_a_scene_anchor(self):
        path = self.chapters / "notes.jsonl"
        path.write_text(json.dumps(dict(self.use, kind="recall")), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing at"):
            read_notes(path)

    def test_individual_knowledge(self):
        with self.assertRaisesRegex(ValueError, "source of their own"):
            audit(self.chapters, [self.know, dict(self.use, who="同伴")])
        with self.assertRaisesRegex(ValueError, "does not support"):
            audit(self.chapters, [dict(self.know, kind="world"), self.use])

    def test_belief_is_not_proof(self):
        guess = dict(self.know, kind="belief")
        with self.assertRaisesRegex(ValueError, "does not support"):
            audit(self.chapters, [guess, self.use])
        audit(self.chapters, [guess, {**self.use, "as": "belief"}])

    def test_context_hides_later_material_and_others(self):
        future = note("future", "know", 3, "未写", who="阿青")
        other = note("other", "know", 1, "开门", who="同伴")
        rows = [self.know, other, future]
        self.assertEqual(context(self.chapters, 1, rows, [], "阿青", 2)["notes"], [])
        self.assertEqual([r["id"] for r in context(self.chapters, 1, rows, [], "阿青")["notes"]], ["saw"])
        result = context(self.chapters, 1, rows, ["信", "钥匙"], line=3)
        self.assertEqual([p["text"] for p in result["passages"]], ["看见信。"])

    def test_thread_can_only_close_once(self):
        thread = note("open", "thread", 1, "开门")
        close = note("end", "close", 2, "还了信", ref="open")
        rows = [thread, close]
        self.assertEqual(len(context(self.chapters, 1, rows, [])["notes"]), 1)
        self.assertEqual(context(self.chapters, 2, rows, [])["notes"], [])
        with self.assertRaisesRegex(ValueError, "open thread"):
            audit(self.chapters, rows + [dict(close, id="again")])

    def test_missing_or_nonunique_evidence(self):
        for quote in ("改写了", "信"):
            with self.subTest(quote=quote), self.assertRaisesRegex(ValueError, "missing or ambiguous"):
                audit(self.chapters, [dict(self.know, quote=quote)])
        with self.assertRaisesRegex(ValueError, "unresolved"):
            audit(self.chapters, [self.use])

    def test_duplicate_record(self):
        path = self.chapters / "notes.jsonl"
        path.write_text((json.dumps(self.know) + "\n") * 2, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_notes(path)


class Assembly(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run = self.root / "original"
        (self.run / "chapters").mkdir(parents=True)
        self.chapter = self.run / "chapters/0001.md"
        self.chapter.write_bytes(b"# One\n\nBody\n")
        self.body = b"# Book\n\n" + self.chapter.read_bytes()
        self.manifest = {"schema": "local_novel_revision.v1", "manuscript_sha256": digest(self.body),
                         "chapters": [{"position": 1, "path": "chapters/0001.md",
                                       "sha256": digest(self.chapter.read_bytes())}]}
        self.save()

    def save(self):
        (self.run / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_rebuild_without_title_field(self):
        with self.assertRaisesRegex(ValueError, "title"):
            assemble(self.run)
        self.assertEqual(assemble(self.run, "Book"), (self.body, 1))
        with self.assertRaisesRegex(ValueError, "differs"):
            assemble(self.run, "New title")

    def test_continuation_nested_hash_and_multiple_chapters(self):
        next_chapter = self.run / "chapters/0002.md"
        next_chapter.write_bytes(b"# Two\n\nAfter\n")
        expected = self.body + b"\n" + next_chapter.read_bytes()
        self.manifest.pop("manuscript_sha256")
        self.manifest.update(schema="local_novel_continuation_manifest.v1", title="Book",
                             chapter_count=2, artifacts={"manuscript.md": {"sha256": digest(expected)}})
        self.manifest["chapters"].append({"position": 2, "path": "chapters/0002.md",
                                          "sha256": digest(next_chapter.read_bytes())})
        self.save()
        self.assertEqual(assemble(self.run), (expected, 2))
        (self.run / "manuscript.md").write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, "existing manuscript"):
            assemble(self.run)

    def test_no_clobber(self):
        outside = self.root / "copy.md"
        cmd = [sys.executable, "-B", HERE / "assemble_local.py", self.run, "--title", "Book", "--out"]
        subprocess.run(cmd + [outside], check=True, capture_output=True)
        self.assertEqual(outside.read_bytes(), self.body)
        outside.write_bytes(b"unchanged")
        for path in (outside, self.run / "new.md"):
            self.assertNotEqual(subprocess.run(cmd + [path], capture_output=True).returncode, 0)
        self.assertEqual(outside.read_bytes(), b"unchanged")
        self.assertFalse((self.run / "new.md").exists())

    def test_source_drift_and_bad_order(self):
        self.chapter.write_bytes(b"edited")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            assemble(self.run, "Book")
        self.manifest["chapters"][0]["position"] = 2
        self.save()
        with self.assertRaisesRegex(ValueError, "order"):
            assemble(self.run, "Book")

    def test_reject_extra_chapter_and_v5(self):
        (self.run / "chapters/0002.md").write_bytes(b"later revision")
        with self.assertRaisesRegex(ValueError, "extra"):
            assemble(self.run, "Book")
        self.manifest["schema"] = "story_novel_v5_artifact_manifest.v1"
        self.save()
        with self.assertRaisesRegex(ValueError, "route V5"):
            assemble(self.run)


if __name__ == "__main__":
    unittest.main()
