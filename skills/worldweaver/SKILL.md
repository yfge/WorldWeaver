---
name: worldweaver
description: Derive story-specific planning, writing and review skills from a fiction brief, then use the pinned skills to draft, continue or edit long-form fiction. Use for character memory, callbacks, offstage developments, continuity audits and manuscript verification.
---

# WorldWeaver

Work in the author's language. The shared root owns the method. Each story owns its sources, three derived skills, manuscript and changing state. Keep the root reusable across genres.

## Choose the scope

- **Derive skills.** Follow [Deriving a story package](references/derive.md). Stop at the validated package when the request ends there. Do not write prose or touch an unrelated book.
- **Start a book or change its creative direction.** Select or derive a package from the author's actual sources before planning. Keep earlier packages and runs intact. Ordinary chapter events belong in the handoff.
- **Continue an existing run.** Verify its binding, read the returned stage files and use the accepted prose. Preserve the existing version even when another is active for new runs.
- **Review supplied prose or try a standalone scene.** Work within the requested window. With no persistent story selected, do not create a book just to perform a bounded exercise. Preserve a read-only request.
- **Verify an existing local manuscript.** Use [assemble_local.py](scripts/assemble_local.py) only for a run with a supported local manifest. Default to verification. Use `--out` only for a requested new copy outside the source run.

Run the commands below from the project root. Keep each book under `books/<story-id>/`. In another host, locate this directory's `scripts/` relative to this file and use the author's project as the working directory.

## Select and read the right methods

For a new run, bind the active package once. For an existing run, go straight to resolution. Use the actual slug, run ID and stage.

```sh
scripts=skills/worldweaver/scripts
python3 -B "$scripts/package_story.py" bind "$story" "$run"
python3 -B "$scripts/resolve_book_skill.py" "books/$story/runs/$run/book-skill-binding.json" "$stage" --root .
```

Use `plan`, `write`, `recover` or `review`. Recovery reuses the writing skill. Use the package’s versioned `methods/references/` when following craft guidance for a bound run. Read the resolved `read_paths`, including the common sources, before composing a brief or making an editorial judgment. Confirm that the package's source revision matches the chosen edition. On a mismatch, identify the changed input and restore it or derive a fresh version as appropriate. Never rewrite an expected hash just to pass.

## Work from what happened

1. **Observe.** Read [world observation](references/world-observation.md). Consider what people would have done while the viewpoint character was elsewhere. Distinguish established consequences, testimony, inference and possible developments. Keep plans separate from facts.
2. **Plan.** Use [craft guidance](references/craft.md) with the story's plan skill. Begin with a consequential choice. Find what the viewpoint character can actually know, who can refuse, what the reader has seen and what a simpler solution would cost. For serial fiction, consult [pacing and payoff](references/web-serial-pacing.md).
3. **Write.** Use the writing skill and the complete previous chapter for continuations. Retrieve the earlier passages that bear on the decision. For an opening, introduce the people and stakes the reader needs now. Keep explanations, working notes, records and identifiers outside the reading copy.
4. **Check.** Follow [continuity](references/continuity.en.md) or [中文版](references/continuity.md) and use [continuity.py](scripts/continuity.py) for source-backed checks. Trace each consequential recollection to the original scene, the character's first access, and the later use. Compare repeated conflicts by who decides, what it costs, and what remains changed.
5. **Review.** A blind reader receives only the complete reading window and neutral questions. Separately, the editor uses the review skill, source passages and actual feedback. Distinguish a contradiction from a deliberate mystery or a taste judgment. Report the smallest affected span and suggest a correction. Only revise when requested. Never invent an independent reading.
6. **Hand off.** Keep accepted prose, pending decisions, changed knowledge, open promises, source locations and package identity together in the run. After an edit, recheck dependent passages and rebuild affected notes. Resume from the last verified state. A failed candidate cannot advance that state.

Local checks cover recorded evidence. They cannot establish reader engagement. Keep simulated feedback separate from real readership. Do not publish, contact external providers or make paid calls without authorization.
