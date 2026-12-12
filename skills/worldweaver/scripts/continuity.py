#!/usr/bin/env python3
"""Search an explicit prose prefix and check source-anchored continuity notes."""
import argparse
import json
from pathlib import Path

USES = {"use", "recall"}
KINDS = {"world", "know", "belief", "thread", "close", "scene"} | USES


def required(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{row.get('id', '?')}: missing {key}")
    return value


def source(chapters, number):
    path = chapters / f"{number:04d}.md"
    if not path.resolve().is_relative_to(chapters.resolve()):
        raise ValueError(f"chapter {number} escapes the selected edition")
    return path.read_text(encoding="utf-8")


def read_notes(ledger, through=None):
    rows = []
    seen = set()
    for line, item in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
        if not item.strip():
            continue
        row = json.loads(item)
        if not isinstance(row, dict) or type(row.get("chapter")) is not int or row["chapter"] < 1:
            raise ValueError(f"ledger line {line}: expected a positive integer chapter")
        if through is not None and row["chapter"] > through:
            continue
        key = required(row, "id")
        kind = required(row, "kind")
        if key in seen or kind not in KINDS:
            raise ValueError(f"{key}: duplicate id or unknown kind {kind}")
        seen.add(key)
        required(row, "quote")
        required(row, "summary")
        if kind in {"know", "belief"} | USES:
            required(row, "who")
        if kind in USES or kind == "close":
            required(row, "ref")
        if kind == "recall":
            required(row, "at")
        elif "at" in row:
            raise ValueError(f"{key}: use kind recall for a past scene")
        if "as" in row and (kind not in USES or row["as"] not in ("know", "belief")):
            raise ValueError(f"{key}: invalid knowledge type")
        rows.append(row)
    return rows


def locate(text, row):
    quote = row["quote"]
    start = text.find(quote)
    if start < 0 or text.find(quote, start + 1) >= 0:
        raise ValueError(f"{row['id']}: missing or ambiguous quote in chapter {row['chapter']}")
    return {**row, "line": text.count("\n", 0, start) + 1, "offset": start}


def position(row):
    return row["chapter"], row["offset"]


def validate(rows):
    """Use the remembered scene as the knowledge cutoff, not the recall chapter."""
    index = {row["id"]: row for row in rows}
    closed = set()
    problems = []
    for row in sorted(rows, key=position):
        key, kind = row["id"], row["kind"]
        if kind not in USES and kind != "close":
            continue
        ref = index.get(row["ref"])
        anchor = index.get(row["at"]) if "at" in row else row
        if not ref or not anchor:
            problems.append(f"{key}: unresolved ref or at")
        elif "at" in row and (anchor["kind"] not in ("world", "scene") or position(anchor) >= position(row)):
            problems.append(f"{key}: at must identify an earlier world event or scene")
        elif position(ref) >= position(anchor):
            problems.append(f"{key}: {ref['id']} at {ref['chapter']}:{ref['line']} unavailable "
                            f"at {anchor['id']} ({anchor['chapter']}:{anchor['line']})")
        elif kind == "close":
            if ref["kind"] != "thread" or ref["id"] in closed:
                problems.append(f"{key}: ref must be an open thread")
            else:
                closed.add(ref["id"])
        elif ref["kind"] != row.get("as", "know"):
            problems.append(f"{key}: {ref['id']} does not support the claimed knowledge or belief")
        elif ref["who"] != row["who"]:
            problems.append(f"{key}: {row['who']} lacks a source of their own for {ref['id']}")
    if problems:
        raise ValueError("\n".join(problems))
    return closed


def audit(chapters, rows):
    if not rows:
        raise ValueError("empty ledger does not constitute a check")
    located = []
    current = None
    for row in sorted(rows, key=lambda r: r["chapter"]):
        if current != row["chapter"]:
            current = row["chapter"]
            text = source(chapters, current)
        located.append(locate(text, row))
    validate(located)
    return {"scope": "listed_evidence_only", "records": len(rows),
            "uses_checked": sum(row["kind"] in USES for row in rows)}


def context(chapters, through, rows, terms, who=None, line=None):
    if through < 1 or (line is not None and line < 1):
        raise ValueError("expected a positive chapter and optional line")
    if who and terms:
        raise ValueError("use --who for personal notes or --find for author research separately")
    by_chapter = {}
    for row in rows:
        if row["chapter"] <= through:
            by_chapter.setdefault(row["chapter"], []).append(row)
    hits, located = [], []
    for number in range(1, through + 1):
        text = source(chapters, number)
        lines = text.splitlines(keepends=True)
        if number == through and line is not None:
            if line > len(lines):
                raise ValueError(f"line {line} outside chapter {number}")
            lines = lines[:line]
        if terms:
            for n, paragraph in enumerate(lines, 1):
                if any(term in paragraph for term in terms):
                    hits.append({"chapter": number, "line": n, "text": paragraph.strip()})
        end = sum(map(len, lines))
        for row in by_chapter.get(number, []):
            record = locate(text, row)
            if record["offset"] + len(record["quote"]) <= end:
                located.append(record)
    closed = validate(located)
    notes = []
    for row in sorted(located, key=position):
        if who:
            if row["kind"] not in ("know", "belief") or row["who"] != who:
                continue
        elif row["kind"] in USES or row["kind"] == "close" or row["id"] in closed:
            continue
        if terms and not any(t in row["quote"] or t in row["summary"] for t in terms):
            continue
        notes.append({k: v for k, v in row.items() if k != "offset"})
    return {"through": through, "line": line, "scope": "personal" if who else "author",
            "notes": notes, "passages": hits}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("audit", "context"))
    parser.add_argument("chapters", type=Path, help="one selected edition's chapters directory")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--through", type=int, help="last included chapter")
    parser.add_argument("--line", type=int, help="last included line in that chapter")
    parser.add_argument("--find", action="append", default=[], help="literal search, repeat for alternatives")
    parser.add_argument("--who", help="return only this person's sourced knowledge and beliefs")
    args = parser.parse_args()
    try:
        if args.command == "audit":
            if not args.ledger or args.through is not None or args.line is not None or args.find or args.who:
                parser.error("audit takes a chapter directory and --ledger only")
            result = audit(args.chapters, read_notes(args.ledger))
        else:
            if args.through is None or not (args.ledger or args.find) or (args.who and not args.ledger):
                parser.error("context needs --through and either --find or --ledger; --who requires --ledger")
            if any(not term.strip() for term in args.find):
                parser.error("empty search term")
            rows = read_notes(args.ledger, args.through) if args.ledger else []
            result = context(args.chapters, args.through, rows, args.find, args.who, args.line)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
