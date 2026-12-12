# Derive one story's skills

The agent reads the brief and writes the three methods. The Python helpers package those files, freeze the inputs and verify later use. Keep all creative material inside the selected book.

## Establish the evidence

1. Use a stable lowercase story slug, a source revision and the intended reading experience. When the brief exists only in the conversation, preserve the author's supplied material as a UTF-8 source file in `books/<story-id>/sources/<revision>/`. Keep guesses separate. Ask only about missing decisions that would materially change the book.
2. Read the selected brief, world rules, characters and relevant outline. For a continuation, inspect actual prose separately. Distinguish fixed facts, intended events, on-page actions, individual beliefs and reader knowledge. Trace significant objects to their holders and access history. Resolve incompatible source revisions explicitly.
3. Read the root's world and craft guidance. Extract the choices this particular story needs. Ask what drives a scene, how news travels, who has the authority to act, how trust changes and what the audience is waiting to see. Give other characters their own interests and expertise. Preserve the author's intended emotional outcomes.

## Write four local files

Use the next unused positive version in `books/<story-id>/skills/vN/`. For each stage write a standard `SKILL.md` with YAML frontmatter containing a matching `name` and a concise one-line `description`. Link to `[Shared sources](../sources.md)` from each skill. Keep versioned input files unchanged. Use a new path for a revised source.

| File | Authoring decision |
| --- | --- |
| `sources.md` | Cite exact files and sections. Record the authority of each source, what remains a proposal, and any conflict resolutions. Separate stable setup from current-run state. |
| `plan-<story-id>/SKILL.md` | Turn the story's distinctive pressures into choices, knowledge boundaries and reveal order. Explain how a discovery can change a decision. |
| `write-<story-id>/SKILL.md` | Describe the cast's differing voices, constraints, habits and levels of access. Provide an opening route and a continuation route from actual prose. |
| `review-<story-id>/SKILL.md` | Identify the book's particular promises, likely shortcuts and evidence that would earn a payoff. Check continuity separately from the desire to read on. |

Try substituting a different cast and setting. If every instruction still fits, return to the sources and make the methods more specific. Avoid copying the same world description into each stage. Changing the story's direction can justify a new version. Moving to the next chapter usually changes only the run.

## Seal the version

Run the following from the project directory, substituting actual values. Repeat `--source` for each stable input relative to the selected book directory. Do not include drafts, handoffs, generated skills or future plans masquerading as events.

```sh
python3 -B skills/worldweaver/scripts/package_story.py seal "$story" \
  --version 1 --revision r1 --source sources/r1/brief.md
```

The helper validates the layout, records source and artifact hashes, snapshots the reusable Markdown methods and sets `active-skills.json` for new runs. It refuses to reseal an existing package. Check each stage with the resolver using the active pointer, then bind the selected version when starting a run.

```sh
for stage in plan write review; do
  python3 -B skills/worldweaver/scripts/resolve_book_skill.py \
    "books/$story/active-skills.json" "$stage" --root . || break
done
```

Inspect the actual methods as well as the hashes. Report the story, source revision, package version and files created. For a derivation-only request, stop here. When the author requests a trial, keep the sample and the reader's observations in their own run. Keep the public root free of these outputs.
