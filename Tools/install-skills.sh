#!/bin/bash
# Installs the agent skills named in Drive files 11 to 14 into .claude/skills. Run from the repository root. Safe to run again.
# Only folders are copied. No collection's own installer runs, apart from the two that Drive names: movement and genny.
set -uo pipefail
src=${SKILL_SOURCES:-/tmp/src} dest=$PWD/.claude/skills failed=()
mkdir -p "$src" "$dest"

get() { [ -d "$src/$2/.git" ] || git clone -q --depth 1 "https://github.com/$1.git" "$src/$2" || failed+=("clone $1"); }
# put <from> <name>: the old one goes first, because npx leaves links and cp cannot copy onto a link.
put() {
  [ -f "$1/SKILL.md" ] || { failed+=("$2"); return; }
  rm -rf "${dest:?}/$2"
  cp -r "$1" "$dest/$2" && rm -rf "$dest/$2/.git" "$dest/$2/__pycache__"
}
# Some collections use the same folder name. The first one keeps it, later ones get a prefix, so nothing is overwritten.
put_as() { put "$1" "$2-$3"; [ -f "$dest/$2-$3/SKILL.md" ] && sed -i "0,/^name:.*/s//name: $2-$3/" "$dest/$2-$3/SKILL.md"; }

# --- Drive 11 A: the whole gamedev pack
get gamedev-skills/awesome-gamedev-agent-skills awesome-gamedev-agent-skills
npx -y skills add gamedev-skills/awesome-gamedev-agent-skills -y >"$src/npx.log" 2>&1 || failed+=("npx skills add")
while read -r f; do d=$(dirname "$f"); put "$d" "$(basename "$d")"; done < <(find "$src/awesome-gamedev-agent-skills/skills" -name SKILL.md)
put "$src/awesome-gamedev-agent-skills/router" router # it is beside the skills folder, so the line above misses it, and npx leaves only a link
rm -rf .agents skills-lock.json # the same files again, for other tools

# --- Drive 11 B, 13 B1, 14: named folders of the Unity knowledge pack
get IdoCohen560/claude-unity-game-studio claude-unity-game-studio
ido=$src/claude-unity-game-studio/unity-knowledge-skills/skills
for s in unity-foundations unity-graphics unity-lighting-vfx unity-physics-queries unity-cinemachine unity-audio unity-ui unity-ui-patterns \
         unity-game-architecture unity-data-driven unity-procedural-gen unity-performance unity-platforms \
         unity-testing unity-editor-tools unity-state-machines unity-async-patterns unity-ecs-dots unity-3d-math unity-input-correctness unity-lifecycle \
         unity-scene-assets; do put "$ido/$s" "$s"; done
put_as "$ido/unity-animation" ido unity-animation

# --- Drive 11 C, 14: the Unity set from scenario-labs
get scenario-labs/skills scen
for d in "$src"/scen/skills/game-engines/unity/scenario-unity-*; do put "$d" "$(basename "$d")"; done

# --- Drive 11 D: specialists
get cbevss/gamedev-character-movement-skill gamedev-character-movement-skill
rm -rf "$dest/gamedev-character-movement"
bash "$src/gamedev-character-movement-skill/install.sh" --project . >/dev/null || failed+=("movement")
get studioigor/3d-animator-skill 3d-animator-skill
put "$src/3d-animator-skill" 3d-animator-skill

# --- Drive 12, 13, 14: named folders of forjia
get acpdk/forjia forjia
for s in cutscene-script cinematics-and-camera storyboard-and-previs cinematography narrative-structure narrative-review dialogue-writing \
         facial-animation voice-and-dialogue-audio spatial-audio audio-to-engine audio-sourcing worldbuilding-and-story procedural-animation \
         engine-unity unity-shaders \
         adaptive-music audio-mix audio-sfx music-production vfx accessibility localization \
         terrain-systems open-world-streaming loading-and-streaming lod-hlod blender-modeling blender-to-engine blender-uv-bake \
         character-modeling model-sourcing asset-production-plan asset-conventions materials-procedural texture-painting textures-to-engine free-assets; do
  if [ -d "$src/awesome-gamedev-agent-skills" ] && [ -n "$(find "$src/awesome-gamedev-agent-skills/skills" -type d -name "$s" -print -quit)" ]; then put_as "$src/forjia/skills/$s" forjia "$s"; else put "$src/forjia/skills/$s" "$s"; fi
done
for s in dialogue-systems unity-animation level-design; do put_as "$src/forjia/skills/$s" forjia "$s"; done

# --- Drive 13: HDRP skill, one folder of a very large repository
[ -d "$src/bab/.git" ] || { git clone -q --depth 1 --filter=blob:none --sparse https://github.com/a5c-ai/babysitter.git "$src/bab" && git -C "$src/bab" sparse-checkout set --no-cone "**/unity-hdrp/**" "LICENSE*"; }
put "$src/bab/library/specializations/game-development/skills/unity-hdrp" unity-hdrp

# --- No licence file in these two, so .gitignore keeps them out of the public repository
get jebster33/blender-pro-modeling blender-pro-modeling
put "$src/blender-pro-modeling" blender-pro-modeling
get ogomez92/genny genny
command -v uv >/dev/null || pip install -q uv --break-system-packages 2>/dev/null || pip install -q uv
export PATH=$HOME/.local/bin:$PATH
(cd "$src/genny" && python3 install.py --tool --dest "$dest/genny" >"$src/genny.log" 2>&1) || failed+=("genny")
genny sfx coin -o /tmp/coin.wav || failed+=("genny check")

for pair in awesome-gamedev-agent-skills:gamedev-skills claude-unity-game-studio:unity-knowledge scen:scenario-labs forjia:forjia bab:unity-hdrp; do
  mkdir -p "$dest/../licences"; cp "$src/${pair%%:*}"/LICENSE* "$dest/../licences/${pair##*:}.txt" 2>/dev/null
done
cp "$src/forjia/NOTICE" "$dest/../licences/forjia-NOTICE.txt" 2>/dev/null
echo "installed: $(ls "$dest" | wc -l)"
[ ${#failed[@]} = 0 ] || { printf 'failed: %s\n' "${failed[@]}"; exit 1; }
