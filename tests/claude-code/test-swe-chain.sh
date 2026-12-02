#!/usr/bin/env bash
# test-swe-chain.sh — static checks for the srepowers-swe idea→ship chain
# (mattpocock v1.3 sync: tdd, implement-spec, pr, retro + GLOSSARY rename).
# All assertions are rg/file-based: no model spend required.
set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SWE="$REPO_ROOT/plugins/srepowers-swe"
CORE="$REPO_ROOT/plugins/srepowers-core"
CATALOG="$CORE/skills/using-srepowers/references/skill-catalog.md"
ROUTER="$CORE/skills/using-srepowers/SKILL.md"

fail() { echo "[FAIL] $1"; exit 1; }

echo "=== Test: srepowers-swe chain (v1.3 sync) ==="

# Mirror contract depends on how THIS tree ships the plugin. The private repo
# mirrors every plugin (a skill in .agents/skills is repo-native discovery);
# a public edition may ship srepowers-swe as OPT-IN — listed in the
# marketplace, installed by name, deliberately NOT mirrored. Read the flag
# rather than assuming either shape, so the same test is correct in both.
if [ -f "$REPO_ROOT/.claude-plugin/marketplace.json" ] && \
   jq -e '.plugins[] | select(.name == "srepowers-swe") | .optIn == true' \
       "$REPO_ROOT/.claude-plugin/marketplace.json" >/dev/null 2>&1; then
    SWE_OPT_IN=1
else
    SWE_OPT_IN=0
fi

# --- New skills exist with matching frontmatter ---
for skill in tdd implement-spec pr retro diagnosing-bugs; do
    dir="$SWE/skills/$skill"
    [ -d "$dir" ] || fail "missing skill directory plugins/srepowers-swe/skills/$skill"
    [ -f "$dir/SKILL.md" ] || fail "missing SKILL.md for $skill"
    rg -q "^name: $skill$" "$dir/SKILL.md" || fail "frontmatter name mismatch for $skill"
    rg -q "^description: " "$dir/SKILL.md" || fail "frontmatter description missing for $skill"
    rg -q '^disable-model-invocation:' "$dir/SKILL.md" && \
        fail "$skill carries nonstandard disable-model-invocation frontmatter"
    rg -q '^metadata:' "$dir/SKILL.md" && \
        fail "$skill carries nonstandard metadata frontmatter (credits belong in CREDITS.md)"
    [ -f "$dir/README.md" ] || fail "missing skill-root README.md for $skill"
    [ -f "$SWE/commands/$skill.md" ] || fail "missing command wrapper for $skill"
    if [ "$SWE_OPT_IN" = "1" ]; then
        # opt-in: the skill must NOT be mirrored — a mirror entry is
        # auto-discovery, which "opt-in" forbids. (-L alone misses a
        # broken link; -e alone misses a dangling one; test both.)
        for mirror in .agents/skills .codex/skills; do
            if [ -e "$REPO_ROOT/$mirror/$skill" ] || [ -L "$REPO_ROOT/$mirror/$skill" ]; then
                fail "opt-in $skill must not be mirrored in $mirror"
            fi
        done
    else
        [ -L "$REPO_ROOT/.agents/skills/$skill" ] || fail "missing .agents/skills/$skill symlink"
        [ -L "$REPO_ROOT/.codex/skills/$skill" ] || fail "missing .codex/skills/$skill symlink"
    fi
done

if [ "$SWE_OPT_IN" = "1" ]; then
    echo "[PASS] tdd, implement-spec, pr, retro: dirs, frontmatter, READMEs, wrappers; opt-in, unmirrored"
else
    echo "[PASS] tdd, implement-spec, pr, retro: dirs, frontmatter, READMEs, wrappers, mirrors"
fi

# --- pr keeps upstream attribution ---
[ -f "$SWE/skills/pr/CREDITS.md" ] || fail "pr is missing CREDITS.md attribution"
rg -q "show-me" "$SWE/skills/pr/CREDITS.md" || fail "pr CREDITS.md lost the show-me attribution"

echo "[PASS] pr CREDITS.md attribution preserved"

# --- implement-spec rewires onto srepowers skills ---
rg -qi "project-onboarding" "$SWE/skills/implement-spec/SKILL.md" || \
    fail "implement-spec does not rewire tracker setup onto project-onboarding"
rg -q "code-reviewer" "$SWE/skills/implement-spec/SKILL.md" || \
    fail "implement-spec does not rewire code review onto code-reviewer"
rg -q "setup-matt-pocock-skills" "$SWE/skills/implement-spec/SKILL.md" && \
    fail "implement-spec still references upstream setup-matt-pocock-skills"

echo "[PASS] implement-spec rewires onto project-onboarding and code-reviewer"

# --- GLOSSARY convention: no stale CONTEXT refs in shipped content ---
# RELEASE-NOTES, docs/, and .git are the audit trail; shipped skill content must be clean.
stale=$(rg -l 'CONTEXT\.md|CONTEXT-MAP|CONTEXT-FORMAT' "$REPO_ROOT/plugins/" 2>/dev/null || true)
[ -z "$stale" ] || fail "stale CONTEXT convention refs in plugins/: $stale"
[ -f "$SWE/skills/domain-modeling/GLOSSARY-FORMAT.md" ] || \
    fail "domain-modeling still carries CONTEXT-FORMAT.md instead of GLOSSARY-FORMAT.md"
rg -q 'GLOSSARY\.md' "$SWE/skills/domain-modeling/SKILL.md" || \
    fail "domain-modeling does not reference GLOSSARY.md"

echo "[PASS] GLOSSARY convention clean across plugins/"

# --- Catalog and routing map ---
rg -q '^## Plugin: srepowers-swe \(21 skills\)$' "$CATALOG" || \
    fail "catalog header does not declare 20 srepowers-swe skills"
for skill in tdd implement-spec pr retro diagnosing-bugs; do
    rg -q "srepowers-swe:$skill" "$CATALOG" || fail "catalog missing row for $skill"
done
rg -q "implement-spec" "$ROUTER" || fail "using-srepowers routing map does not route implement-spec"

echo "[PASS] catalog (21 skills) and routing map updated"

echo ""
echo "=== All srepowers-swe chain tests passed ==="
