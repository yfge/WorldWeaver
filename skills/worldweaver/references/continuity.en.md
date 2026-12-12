# Checking knowledge and callbacks

[简体中文](continuity.md)

Start from the choice a character faces. Find the original scene using names, aliases, distinctive objects or fragments of dialogue. Read the surrounding passages to establish who was present, who heard, and who drew an inference. A failed literal search is inconclusive.

## Choose one edition

Keep a separate `continuity.jsonl` per run. In the handoff, identify the selected edition, chapter hashes or manuscript hash, and the range checked. When using a revision alongside older chapters, prepare a working copy with one file per chapter and record the source of each replacement. Never merge by modification time alone.

From the project root, set `chapters` to the directory of numbered Markdown files and `ledger` to the JSONL file. Use only the prefix available at the scene in question.

```sh
tool=skills/worldweaver/scripts/continuity.py
python3 -B "$tool" context "$chapters" --through 8 --find ferry --find pier
python3 -B "$tool" context "$chapters" --through 8 --line 12 --ledger "$ledger" --who Lin
python3 -B "$tool" context "$chapters" --through 8 --ledger "$ledger"
python3 -B "$tool" audit "$chapters" --ledger "$ledger"
```

The first command is author research. The second returns only the named character's recorded knowledge and beliefs through the given line. The third returns author notes and open threads. Preserve uncertainty and check for superseded beliefs before writing. Keep author notes out of blind reading copies.

## Record only consequential evidence

Use one object per line with a unique `id`, a positive `chapter`, a `quote` found exactly once in the chapter, a `kind`, and a short `summary` limited to the evidence at that point.

| Kind | Meaning and additional fields |
| --- | --- |
| `world` | An established event or consequence, including a change of custody. Keep proposed offstage developments in planning until supported. |
| `scene` | A moment to refer back to. Record the pressure, decision, cost and lasting change when relevant. |
| `know` / `belief` | Use `who` for the individual. Hearing a claim establishes that it was made. Record uncertain conclusions as beliefs. |
| `use` | Set `who` and `ref` to the person acting and their own earlier source. Use `"as":"belief"` for a guess. When news travels, record the recipient's access separately. |
| `recall` | Include the fields for `use` and an `at` reference to an earlier `scene` or `world` record. Use this for claims of knowledge at that moment. A present-day reinterpretation belongs to the present. |
| `thread` / `close` | Keep the holder, unresolved question and possible trigger in a thread. Link an actual resolution with `ref`. Mentioning an old object again need not settle its meaning. |

## Check the prose again

Look for implicit premises in dialogue, memories, first meetings, and first successful uses of a capability. Compare them with the recorded evidence. Run the audit after updating changed quotes. Review both the original passage and its distant callback, even if adjacent chapters read smoothly.

The checker uses textual order. For flashbacks, parallel timelines or delayed revelations, compare story time, the character's access, and what readers have seen separately. Explain exceptions with source passages. After revising an earlier event, recheck later uses and mark any unexamined conclusions as unresolved.
