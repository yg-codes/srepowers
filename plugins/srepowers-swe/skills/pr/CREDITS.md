# Credits and License

## Base skill

`pr` is ported from [mattpocock/skills](https://github.com/mattpocock/skills)
`engineering/pr` (v1.3, `d81f3a1`, MIT, © Matt Pocock), rewired onto srepowers
skill names. Its README records the rewires and what was dropped.

## The copied `show-me` material

The **Summary** section's menu of visuals (pseudocode, call trees, component
trees, file trees, Mermaid, diffs) and its placement guidance come from
[Dex Horthy](https://github.com/dexhorthy)'s
[`show-me`](https://github.com/humanlayer/humanlayer) skill, reproduced almost
word for word and aimed at a diff instead of a live conversation. `pr` does not
depend on `show-me` as a skill (it isn't part of this repo, and a hard
dependency would break standalone installs), so the content is copied in rather
than pointed at; this file is the attribution a dependency would otherwise have
carried.

## License terms for the copied material

- **Source:** [`apps/riptide-humanlayer-claude-plugin/skills/show-me/SKILL.md`](https://github.com/humanlayer/humanlayer/blob/0dbe4f58f0df9e337783defb2928e8ab18b88725/apps/riptide-humanlayer-claude-plugin/skills/show-me/SKILL.md)
  in `humanlayer/humanlayer`, pinned at commit `0dbe4f58f0df9e337783defb2928e8ab18b88725`.
- **Copyright:** 2025-2026 QueryTale, Inc. d/b/a HumanLayer.
- **License:** Apache License 2.0 — **not** MIT, unlike this repo's other
  upstreams. The license text is retained verbatim alongside this file in
  [`LICENSE`](LICENSE). The `show-me` skill is not among the MIT exceptions
  listed in the upstream [`NOTICE`](https://github.com/humanlayer/humanlayer/blob/main/NOTICE).
- **Changes made:** the menu is re-aimed at a pull-request diff instead of a
  live conversation, and the surrounding skill body is original to SREPowers.
