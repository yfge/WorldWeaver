#!/usr/bin/env python3
"""Seal agent-authored story skills or bind a new run to an existing version."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from resolve_book_skill import load_object, resolve_binding, within

SKILL = Path(__file__).resolve().parents[1]
STAGES = ("plan", "write", "review")


def slug(value):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) or len(value) > 57:
        raise ValueError("expected a lowercase slug of up to 57 characters")
    return value


def child(parent, relative):
    path = within(parent, relative, "input")
    if path != parent / relative or ".." in Path(relative).parts:
        raise ValueError(f"expected a direct path without symlinks: {relative}")
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def as_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def create(path, content):
    with path.open("x", encoding="utf-8") as file:
        file.write(content)


def validate_skill(path, name):
    text = path.read_text(encoding="utf-8")
    head, marker, body = text.partition("\n---\n")
    if not marker or not head.startswith("---\n") or not body.strip():
        raise ValueError(f"{path}: expected skill frontmatter and instructions")
    fields = {}
    for line in head.splitlines()[1:]:
        key, sep, val = line.partition(":")
        if not sep or key not in ("name", "description") or key in fields or not val.strip():
            raise ValueError(f"{path}: use one name and one single-line description")
        fields[key] = val.strip().strip("'\"")
    if fields.get("name") != name or not fields.get("description", "").strip():
        raise ValueError(f"{path}: expected name {name} and a description")
    if "](../sources.md)" not in body:
        raise ValueError(f"{path}: link to ../sources.md")


def seal(root, story, version, revision, inputs):
    book = child(root, f"books/{slug(story)}")
    if version < 1 or not revision.strip() or not inputs:
        raise ValueError("a positive version, source revision and stable inputs are required")
    package = child(book, f"skills/v{version}")
    manifest = package / "package.json"
    active = child(book, "active-skills.json")
    if manifest.exists():
        raise ValueError(f"version already sealed: {manifest}")
    if active.exists():
        previous = load_object(active)
        if previous.get("story_id") != story:
            raise ValueError("active pointer belongs to a different story")
        prev = within(root, previous.get("package"), "active package")
        if digest(prev) != previous.get("package_sha256") or load_object(prev)["version"] >= version:
            raise ValueError("check the active package and choose a higher version")
    shared = child(package, "sources.md")
    if not shared.read_text(encoding="utf-8").strip():
        raise ValueError("the shared source map is empty")
    stages = {stage: f"{stage}-{story}/SKILL.md" for stage in STAGES}
    for stage, relative in stages.items():
        validate_skill(child(package, relative), f"{stage}-{story}")
    sources = {}
    for relative in inputs:
        source = child(book, relative)
        if source.relative_to(book).parts[:1] != ("sources",) or not source.is_file():
            raise ValueError("keep stable inputs under the selected book's sources/ directory")
        sources[source.relative_to(root).as_posix()] = digest(source)
    artifacts = {name: digest(package / name) for name in ["sources.md", *stages.values()]}
    # Snapshot the methods so upgrading the public skill cannot invalidate old runs.
    methods = {}
    for doc in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]:
        name = "root.md" if doc.name == "SKILL.md" else "references/" + doc.name
        target = child(package, "methods/" + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with target.open("xb") as file:
                file.write(doc.read_bytes())
        if digest(target) != digest(doc):
            raise ValueError(f"method snapshot mismatch: {target}")
        methods[target.relative_to(root).as_posix()] = digest(target)
    data = dict(story_id=story, source_revision=revision, version=version,
                stages=stages, shared=["sources.md"], artifacts=artifacts,
                sources=sources, methods=methods, provenance={"packager": "worldweaver"})
    create(manifest, as_json(data))
    pointer = dict(story_id=story, package=manifest.relative_to(root).as_posix(),
                   package_sha256=digest(manifest))
    with tempfile.TemporaryDirectory(dir=book) as tmp:
        staged = Path(tmp) / "pointer.json"
        create(staged, as_json(pointer))
        resolve_binding(staged, "plan", root)
        staged.replace(active)
    return pointer


def bind(root, story, run):
    book = child(root, f"books/{slug(story)}")
    pointer = child(book, "active-skills.json")
    binding = child(book, f"runs/{slug(run)}/book-skill-binding.json")
    if binding.exists():
        raise ValueError(f"run already bound; resolve the existing binding: {binding}")
    selected = load_object(pointer)
    if selected.get("story_id") != story:
        raise ValueError("active pointer belongs to a different story")
    package = within(root, selected.get("package"), "package")
    if not package.is_relative_to(book / "skills"):
        raise ValueError("active package outside the selected book")
    binding.parent.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=book) as tmp:
        snapshot = Path(tmp) / binding.name
        create(snapshot, as_json(selected))
        resolve_binding(snapshot, "plan", root)
        binding.parent.mkdir(exist_ok=False)
        snapshot.replace(binding)
    return {"binding": binding.relative_to(root).as_posix(), **selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    pack = actions.add_parser("seal")
    pack.add_argument("story")
    pack.add_argument("--version", type=int, required=True)
    pack.add_argument("--revision", required=True)
    pack.add_argument("--source", action="append", required=True)
    select = actions.add_parser("bind")
    select.add_argument("story")
    select.add_argument("run")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    try:
        if args.action == "seal":
            result = seal(root, args.story, args.version, args.revision, args.source)
        else:
            result = bind(root, args.story, args.run)
        print(as_json(result), end="")
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
