---
name: fact-check
description: Verify a generated document against actual code and git history
---

Load the frank-visual-explainer skill and fact-check the document at `$@`. With no path, look for the newest rendered HTML report in the current worktree's established report directory or its `reports/` directory. Exclude `.src.html` source files.

1. Extract every claim that you can verify: paths, names, behavior, data flow, APIs, commands, dependencies, tests, numbers, and git history. Skip opinions.
2. Check each claim against the source or `git show`. Mark it verified, corrected, unsupported, or unverifiable.
3. Fix errors with small edits to the page's source (`<name>.src.html` when it exists, else the HTML) and render again; keep its structure and style. A wrong edge or label is a wrong claim too.
4. Add a verification strip at the top: counts per status as chips, with a `<details>` list of what changed.

For HTML, return the two Orca terminal links from `SKILL.md`. For Markdown, link to the file.
