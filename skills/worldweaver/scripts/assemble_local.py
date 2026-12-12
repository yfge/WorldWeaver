#!/usr/bin/env python3
"""Verify and optionally reproduce a local novel manuscript without editing its run."""
import argparse
import hashlib
import json
from pathlib import Path

LOCAL = {"local_novel_revision.v1", "local_novel_continuation_manifest.v1"}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def assemble(run, title=None):
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema") not in LOCAL:
        raise ValueError("expected a local revision or continuation manifest; route V5 to its own validator")
    rows = manifest.get("chapters")
    if not isinstance(rows, list) or not rows:
        raise ValueError("missing chapter list")
    count = manifest.get("chapter_count", len(rows))
    if type(count) is not int or count != len(rows):
        raise ValueError("chapter_count disagrees with the chapter list")
    expected = [f"chapters/{i:04d}.md" for i in range(1, count + 1)]
    actual = {p.relative_to(run).as_posix() for p in (run / "chapters").glob("*.md") if p.stem.isdigit()}
    if actual != set(expected):
        raise ValueError(f"missing or extra numbered chapter files: {sorted(actual ^ set(expected))}")
    chapters = []
    for i, (row, name) in enumerate(zip(rows, expected), 1):
        if (not isinstance(row, dict) or type(row.get("position")) is not int
                or row["position"] != i or row.get("path") != name):
            raise ValueError(f"invalid order or path at chapter {i}")
        path = run / name
        if not path.resolve().is_relative_to(run.resolve()):
            raise ValueError(f"path escapes run: {name}")
        data = path.read_bytes()
        if digest(data) != row.get("sha256"):
            raise ValueError(f"chapter hash mismatch: {name}")
        body = data.decode("utf-8").strip()
        if not body.startswith("# ") or not body.partition("\n")[2].strip():
            raise ValueError(f"missing title or prose: {name}")
        chapters.append(body)

    hashes = [manifest.get("manuscript_sha256"),
              manifest.get("artifacts", {}).get("manuscript.md", {}).get("sha256")]
    hashes = [value for value in hashes if value is not None]
    if not hashes or not all(h == hashes[0] for h in hashes):
        raise ValueError("missing or conflicting manuscript hashes")
    original = run / "manuscript.md"
    if original.exists():
        raw = original.read_bytes()
        if digest(raw) != hashes[0]:
            raise ValueError("existing manuscript hash mismatch")
        header = raw.decode("utf-8").partition("\n")[0]
        if not header.startswith("# "):
            raise ValueError("missing manuscript H1")
        title = title or manifest.get("title") or header[2:]
    else:
        title = title or manifest.get("title")
    if not isinstance(title, str) or not title.strip() or len(title.splitlines()) != 1:
        raise ValueError("supply the original manuscript H1 text via --title")
    result = ("# " + title + "\n\n" + "\n\n".join(chapters) + "\n").encode("utf-8")
    if digest(result) != hashes[0]:
        raise ValueError("reassembled text differs from the recorded manuscript")
    return result, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--title", help="exact original title without '# ' if the manuscript is missing")
    parser.add_argument("--out", type=Path, help="new file outside the source run; default verifies only")
    args = parser.parse_args()
    try:
        data, count = assemble(args.run, args.title)
        if args.out:
            if args.out.resolve().is_relative_to(args.run.resolve()):
                raise ValueError("keep the source run immutable; choose an outside destination")
            with args.out.open("xb") as f:
                f.write(data)
        print(json.dumps({"chapters": count, "sha256": digest(data), "bytes": len(data),
                          "scope": "local_text_only", "output": str(args.out) if args.out else None}))
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
