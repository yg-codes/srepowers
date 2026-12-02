#!/usr/bin/env bash
# Regression: the staged (public-edition) README must not tell visitors to
# install plugins the edition does not ship, and must not contain local
# filesystem paths (/home/...). Both defects shipped in public v5.41.2 —
# install lines for unshipped plugins read "plugin not found" for visitors,
# and a Codex example leaked a local path. Also guard the opt-in install
# instructions and preserve complete Codex plugin descriptions.
#
# Runs the ACTUAL stager against a prepared copy (same pattern as the
# notes-label test: CI checkouts carry no pattern files, so both are
# synthesized; re-entrancy guard against the parity family).
set -euo pipefail

if [ "${SREPOWERS_README_TEST:-0}" = "1" ]; then
    echo "ok   (nested invocation — re-entrancy guard)"
    exit 0
fi

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/src"
cp -a "$REPO_ROOT/." "$TMP/src/"
if [ ! -f "$TMP/src/.leakpatterns" ]; then
    _t="zzsynthetic-readme-""site"; printf '%s\tsynthetic\n' "$_t" > "$TMP/src/.leakpatterns"
fi
if [ ! -f "$TMP/src/.editionpatterns" ]; then
    _t2="zzsynthetic-readme-""edition"; printf '%s\tsynthetic\n' "$_t2" > "$TMP/src/.editionpatterns"
fi
( cd "$TMP/src" && git add tests/ >/dev/null 2>&1; \
  git -c user.name=ci -c user.email=ci@example.invalid commit -q -am "test env" >/dev/null 2>&1 || true )

( cd "$TMP/src" && SREPOWERS_README_TEST=1 DEST="$TMP/dest" bash scripts/publish-edition.sh ) >"$TMP/run.log" 2>&1 \
    || { cat "$TMP/run.log" >&2; echo "FAIL: stager run failed" >&2; exit 1; }

README="$TMP/dest/README.md"
fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

[ -f "$README" ] || fail "staged README missing"

# shipped plugins per the stager default: core + infra (default) + swe (opt-in)
if grep -qE '/plugin install srepowers-(domain|private)@' "$README"; then
    fail "staged README installs unshipped plugins"
fi
if grep -q 'srepowers-domain@srepowers-marketplace\|srepowers-private@srepowers-marketplace' "$README"; then
    fail "staged README names unshipped plugins in install context"
fi
# Codex install steps must not name unshipped plugins either
if grep -qE '^[-`* ]*`srepowers-(domain|private)`' "$README"; then
    fail "staged README names unshipped plugins in install-section bullets"
fi
# No count-dependent 'five' wording in install sections
if grep -qiE 'install all five|all five at once|pulls all five' "$README"; then
    fail "staged README has count-dependent 'five' install wording"
fi
grep -q '/plugin install srepowers-core@srepowers-marketplace' "$README" \
    || fail "staged README lost the core install line"
grep -q '/plugin install srepowers-infra@srepowers-marketplace' "$README" \
    || fail "staged README lost the infra install line"
grep -n '/home/' "$README" | head -3 >&2 || true
if grep -q '/home/' "$README"; then
    fail "staged README contains a local filesystem path"
fi

# Opt-in boundary: swe is installed BY NAME, never by the combined command.
optional=$(grep -F -A 4 -x 'Optional: install srepowers-swe by name:' "$README") \
    || fail "staged README lost the separate opt-in install instructions"
[ "$optional" = $'Optional: install srepowers-swe by name:\n\n```bash\n/plugin install srepowers-swe@srepowers-marketplace\n```' ] \
    || fail "opt-in install must be in its own command block"
[ "$(grep -cFx '/plugin install srepowers-swe@srepowers-marketplace' "$README")" = 1 ] \
    || fail "opt-in install command appears more than once"
combined="$(grep -E '^/plugin install srepowers-[a-z]+@srepowers-marketplace( srepowers-[a-z]+@srepowers-marketplace)+$' "$README")" \
    || fail "staged README lost the combined install command"
[ "$combined" = '/plugin install srepowers-core@srepowers-marketplace srepowers-infra@srepowers-marketplace' ] \
    || fail "combined install command must contain only core and infra"
for plugin in srepowers-core srepowers-infra srepowers-swe; do
    description=$(grep -E "^- \`$plugin\`( \\(opt-in\\))? — [^[:space:]].+$" "$TMP/src/README.md") \
        || fail "source Codex bullet lost the description for $plugin"
    description=${description#* — }
    label=''
    if [ "$plugin" = srepowers-swe ]; then label=' (opt-in)'; fi
    grep -Fxq -- "- \`$plugin\`$label — $description" "$README" \
        || fail "Codex install bullet lost the description or opt-in label for $plugin"
done
if grep -qi 'marketplace install pulls all plugins at once' "$README"; then
    fail "staged README claims the marketplace installs every plugin"
fi
grep -Fxq 'Adding the marketplace lists the available plugins. Install only the plugins you want.' "$README" \
    || fail "staged README lost the marketplace versus install distinction"
python3 - "$TMP/dest" <<'PY'
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
readme = (root / "README.md").read_text()
claude = readme.split("### Claude Code Marketplace\n", 1)[1].split("\n### ", 1)[0]
blocks = re.findall(r"^```bash\n(.*?)\n```$", claude, re.M | re.S)
if len(blocks) != 3 or blocks[0].splitlines() != [
    "/plugin marketplace add yg-codes/srepowers",
    "/plugin install srepowers-core@srepowers-marketplace",
    "/plugin install srepowers-infra@srepowers-marketplace",
]:
    sys.exit("FAIL: first Claude install block must contain only marketplace, core, and infra")
codex = readme.split("### Codex Marketplace Install\n", 1)[1].split("\n### ", 1)[0]
examples = re.search(r"^You should see skills such as (.+)$", codex, re.M)
if examples is None:
    sys.exit("FAIL: Codex verification examples missing")
skills = re.findall(r"`([^`]+)`", examples[1])
default_skills = {p.name for p in (root / ".agents/skills").iterdir() if p.is_symlink()}
if not skills or not set(skills) <= default_skills:
    sys.exit("FAIL: Codex verification must name only default edition skills")
PY
grep -q 'plus the \*\*opt-in\*\* srepowers-swe plugin (installed by name)' "$README" \
    || fail "staged README banner lost the opt-in wording"

# Mirrors: default skills only. An opt-in skill in a mirror would be
# auto-discovered by a repo-native agent — the thing "opt-in" forbids.
for mirror in .agents/skills .codex/skills; do
    if [ -e "$TMP/dest/$mirror/ponytail" ] || [ -L "$TMP/dest/$mirror/ponytail" ]; then
        fail "$mirror mirrors an opt-in swe skill"
    fi
    [ -L "$TMP/dest/$mirror/test-driven-operation" ] \
        || fail "$mirror lost a default skill"
done

# Intro prose: swe ships in THIS edition as opt-in; the claim is true and marked
if grep -qE 'it also ships an \*\*opt-in\*\* `srepowers-swe`' "$README"; then
    fail "staged README intro still carries the private-repo swe wording"
fi
grep -q 'this edition also ships the \*\*opt-in\*\* `srepowers-swe`' "$README" \
    || fail "staged README intro lost the edition opt-in swe wording"

echo "ok   install lines: core+infra combined, swe by name only"
echo "ok   mirrors: default skills only, no opt-in skill"
echo "ok   no /home/ paths"
echo "PASS: staged README edition-conditioning regression"
