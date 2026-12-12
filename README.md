# WorldWeaver

**English** · [简体中文](README.zh-CN.md)

*The world keeps moving when the protagonist leaves the page.*

**WorldWeaver is a root skill that generates skills for your story.** Give it a brief, world rules, and character relationships. It turns them into three reusable skills for planning, writing and continuing chapters, and editorial review.

The public repository contains the root skill, its references, and local tools. Your sources, generated skills, manuscripts, and reviews stay in your own workspace.

Suppose the town council closes the ferry crossing while Lin is away. The reader sees the vote. Lin returns to an empty pier. Should he go straight to the council chamber, or wait for the next boat?

The answer depends on **when Lin learned about the vote**. WorldWeaver keeps that question separate from when the vote happened and when the reader saw it.

## Quick start

Use an AI assistant that can read and write project files, such as Codex, and Python 3.9 or later. The scripts use only the standard library.

```sh
git clone https://github.com/yfge/WorldWeaver.git
cd WorldWeaver
```

Open the cloned project in Codex. [AGENTS.md](AGENTS.md) points to the single [root skill](skills/worldweaver/SKILL.md). With another assistant, ask it to read that entry point first. Run all commands from the repository root.

### 1. Derive skills from a brief

Put a brief in `books/<story-id>/sources/r1/brief.md` or supply it in the conversation. Replace `river-town` with your own story ID.

> Use WorldWeaver to derive the first skill package for river-town from my brief. Save the brief under this book’s sources/r1 directory. Separate fixed world rules, character knowledge, and future plans. Generate planning, writing and continuation, and review skills. Verify all three stages and stop before drafting any prose.

The agent translates the brief into decisions specific to this book. Suppose only those who attended the vote know how individual council members voted.

| Generated locally | How it applies to this story |
| --- | --- |
| `plan-<story-id>` | Decide when Lin can read the notice and who has reason to hide the vote. |
| `write-<story-id>` | Continue from the previous ending. Let Lin act on what he has seen or heard. |
| `review-<story-id>` | Trace his conclusions to the text. Flag memories that rely on information only the reader has. |

The three skills share a `sources.md` in `books/<story-id>/skills/v1/`. The packaging tool verifies the files and records hashes. The book's `active-skills.json` selects the default for new runs. See [how derivation works](skills/worldweaver/references/derive.md).

### 2. Start a writing run

> Start a first-draft run for river-town and bind it to the current package. Use the planning skill to stage the first conflict, draft the opening with the writing skill, then check who knows what with the review skill. Keep the reading copy separate from the notes.

An existing run keeps its version in `books/<story-id>/runs/<run-id>/book-skill-binding.json`. Derive a new version when the creative direction changes. Record everyday story developments in the handoff. The default [.gitignore](.gitignore) excludes all of `books/`, so back up your private work separately.

### Or try a single scene

Try this prompt in a fresh session.

> Write a standalone scene of about 300 words. The reader saw the council vote to close the ferry crossing. Lin was away and has just reached the empty pier. Stay in his point of view. Let something he can observe change his next decision. After the scene, list what he knows, what he suspects, and one question still open. Keep this experiment separate from existing books.

For a continuation, specify the manuscript version, the last accepted chapter, and the scope of the next scene. Give the agent the latest handoff if you have one. For a read-only review, ask it to cite the original passage and the later callback before suggesting a change.

## Try a continuity check

The local tools use the Python 3.9+ standard library. Run the following blocks in order from the project root in a POSIX shell. They create a temporary example and make no model calls.

### 1. Record what happened

Keep numbered chapters in Markdown and continuity notes in a separate JSONL file. Each quote must occur exactly once in its chapter.

```sh
tool=skills/worldweaver/scripts/continuity.py
demo=$(mktemp -d)
mkdir "$demo/chapters"
printf '%s\n' '# The vote' '' 'The council voted to close the crossing.' > "$demo/chapters/0001.md"
printf '%s\n' '# The pier' '' 'Lin sat on his suitcase.' 'Lin read the closure notice.' > "$demo/chapters/0002.md"
cat > "$demo/continuity.jsonl" <<'JSONL'
{"id":"vote","chapter":1,"kind":"world","quote":"The council voted to close the crossing.","summary":"The council has decided to stop the ferry."}
{"id":"notice","chapter":2,"kind":"know","who":"Lin","quote":"Lin read the closure notice.","summary":"Lin knows the crossing is closed."}
JSONL
```

### 2. Compare two moments

```sh
python3 -B "$tool" context "$demo/chapters" --through 2 --line 3 --ledger "$demo/continuity.jsonl" --who Lin
python3 -B "$tool" context "$demo/chapters" --through 2 --ledger "$demo/continuity.jsonl" --who Lin
python3 -B "$tool" audit "$demo/chapters" --ledger "$demo/continuity.jsonl"
```

The first query returns an empty `notes` list. One line later, the second returns `notice`. Lin now knows the crossing is closed. The text still gives him no reason to know who voted for it.

### 3. Test a faulty memory

Append a third chapter that places Lin's knowledge too early.

```sh
printf '%s\n' '# Later' '' 'Lin had known about the closure at the time of the vote.' > "$demo/chapters/0003.md"
cat >> "$demo/continuity.jsonl" <<'JSONL'
{"id":"memory","chapter":3,"kind":"recall","who":"Lin","ref":"notice","at":"vote","quote":"Lin had known about the closure at the time of the vote.","summary":"Lin claims he knew at the vote."}
JSONL
python3 -B "$tool" audit "$demo/chapters" --ledger "$demo/continuity.jsonl"
```

This last command **should fail** with `unavailable at vote`. The cited evidence comes from chapter 2, after the scene in chapter 1. Check for an earlier source before changing the prose.

## Working on a longer story

| Task | What to carry forward |
| --- | --- |
| Plan the next scene | Consider what other characters did while the protagonist was away. Keep possible developments separate from established events. |
| Write a callback | Find the original passage. Ask whose options, relationships, or costs change because of it. |
| Review a revision | Recheck later scenes that rely on the changed fact. A blind reader gets the prose alone. |
| Resume in another session | Record the selected draft, the last verified chapter, unresolved promises, and what each character still cannot know. |

The [continuity guide](skills/worldweaver/references/continuity.en.md) documents the record types, including `belief`, `use`, `thread`, and `close`. The [world observation guide](skills/worldweaver/references/world-observation.md) covers offstage events and narrative selection.

## Verify a manuscript

Run `python3 -B skills/worldweaver/scripts/assemble_local.py RUN_DIR` with the directory containing `manifest.json` and `chapters/`. The default checks chapter order, file hashes, and the reconstructed manuscript without writing files. To save a copy, add `--out` with a new path outside the source directory.

This command supports `local_novel_continuation_manifest.v1` and `local_novel_revision.v1`. Other manifest formats need their own validators.

Run the isolated tests with the following command.

```sh
python3 -B -m unittest discover -s skills/worldweaver/scripts -v
```

## What the checks establish

An author or agent must identify the relevant claims and record their sources. The checker verifies the supplied quotes, references, character identities, and order in the text. An editor still needs to interpret nonlinear timelines, spot omissions, and judge whether a callback earns its place. A matching manuscript hash confirms the edition. Reader engagement requires feedback from readers.

## License

[MIT](LICENSE) · Copyright © 2026 yfge
