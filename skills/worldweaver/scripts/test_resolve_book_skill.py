#!/usr/bin/env python3
"""Run the resolver against a temporary package, mutations, and path escapes."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    script = Path(__file__).with_name("resolve_book_skill.py")
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary).resolve()
        root = base / "project"
        package_root = root / "books/example/skills/v1"
        package_root.mkdir(parents=True)
        source = root / "seed.json"
        source.write_text('{"story_id": "example"}', encoding="utf-8")
        method = root / "method.md"
        method.write_text("Generic method", encoding="utf-8")
        outside = base / "outside.md"
        outside.write_text("Outside project", encoding="utf-8")
        stages = {name: f"{name}-example/SKILL.md" for name in ("plan", "write", "review")}
        for name in [*stages.values(), "sources.md"]:
            path = package_root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"Content of {name}", encoding="utf-8")
        package = {
            "story_id": "example", "source_revision": "r1", "version": 1,
            "stages": stages, "shared": ["sources.md"],
            "artifacts": {name: digest(package_root / name) for name in [*stages.values(), "sources.md"]},
            "sources": {"seed.json": digest(source)},
            "methods": {"method.md": digest(method)},
            "provenance": {"kind": "test"},
        }
        package_path = package_root / "package.json"
        binding_path = root / "book-skill-binding.json"

        def save(value=None, binding_changes=None):
            package_path.write_text(json.dumps(package if value is None else value), encoding="utf-8")
            binding = {
                "story_id": "example", "package": str(package_path.relative_to(root)),
                "package_sha256": digest(package_path),
            }
            binding.update(binding_changes or {})
            binding_path.write_text(json.dumps(binding), encoding="utf-8")

        checks = 0

        def run(stage="write", valid=True, binding=None):
            nonlocal checks
            checks += 1
            result = subprocess.run(
                [sys.executable, str(script), str(binding or binding_path), stage, "--root", str(root)],
                capture_output=True, text=True, check=False,
            )
            if valid:
                assert result.returncode == 0, result.stderr
                assert not result.stderr, result.stderr
                return json.loads(result.stdout)
            assert result.returncode != 0, result.stdout
            assert result.stderr and "Traceback" not in result.stderr, result.stderr
            assert not result.stdout, result.stdout

        save()
        write = run(binding="book-skill-binding.json")
        assert write["status"] == "resolved" and write["stage"] == "write"
        assert (write["story_id"], write["source_revision"], write["version"]) == ("example", "r1", 1)
        assert write["package"] == str(package_path) and write["package_sha256"] == digest(package_path)
        assert write["read_paths"] == [str(package_root / stages["write"]), str(package_root / "sources.md")]
        assert run("recover") == write
        for stage in ("plan", "review"):
            assert run(stage)["read_paths"][0] == str(package_root / stages[stage])

        for path in (source, method, package_root / stages["review"], package_root / "sources.md", package_path):
            original = path.read_bytes()
            path.write_bytes(original + b" changed")
            run(valid=False)
            path.write_bytes(original)

        save(binding_changes={"story_id": "another-book"})
        run(valid=False)
        save(binding_changes={"package": "../outside.md", "package_sha256": digest(outside)})
        run(valid=False)

        mutations = []
        missing_stage = copy.deepcopy(package)
        del missing_stage["stages"]["review"]
        mutations.append(missing_stage)
        for field, value in (("version", 0), ("version", True), ("methods", []), ("sources", {}), ("methods", {}), ("shared", []), ("provenance", None)):
            changed = copy.deepcopy(package)
            changed[field] = value
            mutations.append(changed)
        uncovered = copy.deepcopy(package)
        del uncovered["artifacts"][stages["plan"]]
        mutations.append(uncovered)
        escaped_source = copy.deepcopy(package)
        escaped_source["sources"] = {"../outside.md": digest(outside)}
        mutations.append(escaped_source)
        escaped_artifact = copy.deepcopy(package)
        escaped_artifact["artifacts"]["../../../../seed.json"] = digest(source)
        mutations.append(escaped_artifact)
        symlink = package_root / "escaped.md"
        symlink.symlink_to(outside)
        escaped_symlink = copy.deepcopy(package)
        escaped_symlink["artifacts"]["escaped.md"] = digest(outside)
        mutations.append(escaped_symlink)
        for changed in mutations:
            save(changed)
            run(valid=False)
        save()
        run(valid=False, binding=outside)
        assert run() == write
        print(f"PASS: {checks} resolver checks")


if __name__ == "__main__":
    main()
