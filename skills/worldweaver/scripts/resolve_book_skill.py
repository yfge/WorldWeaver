#!/usr/bin/env python3
"""Validate a fixed book-skill binding and return the files a stage must read."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def within(root, value, label, allow_absolute=False):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected a nonempty path")
    path = Path(value)
    if path.is_absolute() and not allow_absolute:
        raise ValueError(f"{label}: expected a relative path: {value}")
    path = (root / path).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"{label}: path escapes {root}: {value}")
    return path


def load_object(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path}")
    return value


def text_field(obj, key, label):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}.{key}: expected a nonempty string")
    return value


def verify_hash(path, expected, label):
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError(f"{label}: invalid SHA-256 for {path}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected.lower():
        raise ValueError(f"{label}: SHA-256 mismatch: {path}")
    return actual


def verify_method_hash(root, path, expected):
    """Verify a pinned method against the live file or its archived exact bytes."""
    try:
        verify_hash(path, expected, "methods")
    except (FileNotFoundError, ValueError):
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
            raise
        archive = path.with_name(f"{path.stem}.{expected.lower()}{path.suffix}")
        if not archive.is_file():
            raise
        archive = within(root, str(archive), "archived method", allow_absolute=True)
        verify_hash(archive, expected, "archived method")


def resolve_binding(binding_path, stage, root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError(f"project root is not a directory: {root}")
    binding_path = within(root, str(binding_path), "binding", allow_absolute=True)
    binding = load_object(binding_path)
    story_id = text_field(binding, "story_id", "binding")
    package_path = within(root, binding.get("package"), "binding.package")
    package_sha256 = verify_hash(package_path, binding.get("package_sha256"), "package")
    package = load_object(package_path)
    if text_field(package, "story_id", "package") != story_id:
        raise ValueError("binding and package story_id do not match")
    source_revision = text_field(package, "source_revision", "package")
    version = package.get("version")
    if type(version) is not int or version < 1:
        raise ValueError("package.version: expected a positive integer")
    for key in ("stages", "artifacts", "sources", "methods"):
        if not isinstance(package.get(key), dict) or not package[key]:
            raise ValueError(f"package.{key}: expected a nonempty object")
    if not package.get("provenance"):
        raise ValueError("package.provenance: missing or empty")
    shared = package.get("shared")
    if not isinstance(shared, list) or "sources.md" not in shared:
        raise ValueError("package.shared: expected a list containing sources.md")

    package_root = package_path.parent
    stages = package["stages"]
    artifacts = package["artifacts"]
    for name in ("plan", "write", "review"):
        relative = text_field(stages, name, "package.stages")
        within(package_root, relative, f"stage {name}")
        if relative not in artifacts:
            raise ValueError(f"stage {name}: not covered by artifacts: {relative}")
    for relative in shared:
        within(package_root, relative, "shared")
        if relative not in artifacts:
            raise ValueError(f"shared file not covered by artifacts: {relative}")

    for group in ("artifacts", "sources", "methods"):
        base = package_root if group == "artifacts" else root
        for relative, expected in package[group].items():
            path = within(base, relative, group)
            if group == "artifacts" and path == package_path:
                raise ValueError("package.json must not include itself in artifacts")
            if group == "methods":
                verify_method_hash(root, path, expected)
            else:
                verify_hash(path, expected, group)

    stage = "write" if stage == "recover" else stage
    if stage not in ("plan", "write", "review"):
        raise ValueError(f"unknown stage: {stage}")
    read_paths = [str(within(package_root, name, "read path")) for name in [stages[stage], *shared]]
    return {
        "status": "resolved",
        "story_id": story_id,
        "source_revision": source_revision,
        "version": version,
        "package": str(package_path),
        "package_sha256": package_sha256,
        "stage": stage,
        "read_paths": list(dict.fromkeys(read_paths)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binding")
    parser.add_argument("stage", choices=("plan", "write", "recover", "review"))
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = resolve_binding(args.binding, args.stage, args.root)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"resolve_book_skill: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
