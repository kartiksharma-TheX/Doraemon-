#!/bin/bash
# Installs the debugging skills named in Drive file 15: 13 skills, then 6 skills and 3 commands from ECC. Run from the repository root.
# Only the named folders are copied. ECC as a whole is never installed. Safe to run again.
set -uo pipefail
src=${SKILL_SOURCES:-/tmp/src} dest=$PWD/.claude/skills failed=() done=()
export GIT_TERMINAL_PROMPT=0
mkdir -p "$src" "$dest" "$dest/../commands" "$dest/../licences"

get() { [ -d "$src/$2/.git" ] || git clone -q --depth 1 "https://github.com/$1.git" "$src/$2" || failed+=("clone $1"); }
# put <from> <name>: the old one goes first. A whole repository is copied without its .git, or Git would treat it as a submodule.
put() {
  [ -f "$src/$1/SKILL.md" ] || { failed+=("$2"); return; }
  rm -rf "${dest:?}/$2"
  cp -r "$src/$1" "$dest/$2" && rm -rf "$dest/$2/.git" && done+=("$2") || failed+=("$2")
}
licence() { cp "$src/$1/${3:-LICENSE}" "$dest/../licences/$2.txt" || failed+=("licence $1"); }

# --- Part A: 13 bug finders and fixers
get mattpocock/skills mp;                    put mp/skills/engineering/diagnosing-bugs diagnosing-bugs; licence mp mattpocock
get obra/superpowers ob;                     put ob/skills/systematic-debugging systematic-debugging; licence ob superpowers
get addyosmani/agent-skills ad;              put ad/skills/debugging-and-error-recovery debugging-and-error-recovery; licence ad addyosmani
get silkyland/reproduce-my-bug rm;           put rm reproduce-my-bug
get xinghe-labs/debug-detective dd;          put dd debug-detective
get joshwoods/josh-skills jw;                put jw/skills/finding-bugs finding-bugs # no licence file, so .gitignore keeps it out of the public repository
get wshobson/agents ws;                      put ws/plugins/agent-teams/skills/parallel-debugging parallel-debugging
                                             put ws/plugins/developer-essentials/skills/debugging-strategies debugging-strategies; licence ws wshobson
get milenkotomic/root-cause rc;              put rc/skills/root-cause root-cause; licence rc root-cause
get eugenelim/agent-ready-repo er;           put er/.claude/skills/bug-fix bug-fix; licence er agent-ready-repo LICENSE-MIT
get scenario-labs/skills scen
for s in scenario-unity-expert scenario-unity-pipeline-automation; do put scen/skills/game-engines/unity/$s $s; done
get IdoCohen560/claude-unity-game-studio claude-unity-game-studio
put claude-unity-game-studio/unity-knowledge-skills/skills/unity-testing unity-testing
a=${#done[@]}

# --- Part B: 6 skills and 3 commands of ECC, nothing else
get affaan-m/ECC ecc; licence ecc ecc
for s in tdd-workflow security-scan git-workflow documentation-lookup error-handling orch-fix-defect; do put ecc/skills/$s $s; done
c=0
for f in build-fix code-review test-coverage; do
  rm -f "$dest/../commands/$f.md"; cp "$src/ecc/commands/$f.md" "$dest/../commands/" && c=$((c + 1)) || failed+=("/$f")
done

echo "debugging skills: $a of 13. ECC skills: $((${#done[@]} - a)) of 6. ECC commands: $c of 3. Failed: ${#failed[@]}."

[ ${#failed[@]} = 0 ] || printf "failed: %s\n" "${failed[@]}"
bash Tools/check-skills.sh && [ ${#failed[@]} = 0 ]
