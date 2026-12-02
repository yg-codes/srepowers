# pr

PR-body craft: a **Summary** in the smallest view that makes the key point
clear (pseudocode, call trees, component trees, file trees, Mermaid,
diffs — matched to the topic), **Evidence** as a before/after pair, and
**Merge Danger** stating whether the change is a one-way or two-way door
plus its blast radius.

- **Ported from** mattpocock/skills `engineering/pr` (v1.3, `d81f3a1`),
  which graduated it out of `in-progress/`.
- **Attribution:** the Summary menu of visuals comes from Dex Horthy's
  `show-me` skill — see `CREDITS.md` (kept verbatim).
- **Frontmatter sanitized** to the repo standard (name + description);
  upstream carries the credits as metadata instead.
- **Reads** `GLOSSARY.md` for domain language (the glossary convention;
  see `domain-modeling` for how the file is maintained).
