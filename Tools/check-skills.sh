#!/bin/bash
# Fails if anything in .claude/skills cannot be loaded by a fresh clone: no SKILL.md, a dead link, or no name in it. Run from the repository root.
bad=0
for d in .claude/skills/*; do
  if [ -L "$d" ]; then echo "link: $d -> $(readlink "$d")"; bad=$((bad + 1))
  elif ! grep -qm1 '^name:' "$d/SKILL.md" 2>/dev/null; then echo "no SKILL.md with a name: $d"; bad=$((bad + 1)); fi
done
echo "$(ls .claude/skills | wc -l) skills, $bad cannot be loaded"
[ "$bad" = 0 ]
