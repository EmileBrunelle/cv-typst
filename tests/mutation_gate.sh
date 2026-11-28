#!/usr/bin/env bash
# Local pre-push mutation gate (never run in CI): `tests/mutation_gate.sh`.
#
# Runs mutmut on the Python modules under scripts/vitae/ changed since the last tag
# (`git describe --tags --abbrev=0`, committed, staged, unstaged and untracked), prints the kill rate per
# module. Exit codes: 0 all modules at or above the threshold; 1 a module is below it (or produced no mutants),
# even if another one also stalled (both are printed); 2 setup problem (venv, tag, module not found);
# 3 a module stalled (verdict "timeout") and none is below the threshold; 130/143 interrupted (SIGINT/SIGTERM).
# Killed = killed + mutmut "timeout" mutants (a mutant that loops forever is caught); skipped and
# untested mutants are not counted. Tests: the tests/unit files that import the module by its dotted path
# (`vitae.verify.declared`, `from vitae.verify import declared`, `verify.declared`), else those naming its basename,
# else all of tests/unit; no xdist.
#
# Environment (all optional):
#   MUTATION_GATE_THRESHOLD   minimum kill rate in percent per module        (default 85)
#   MUTATION_GATE_VENV        Python 3.11 venv with mutmut + the test deps    (default ~/.cache/vitae-mut311)
#   MUTATION_GATE_MODULES     space-separated modules to test instead of the changed ones,
#                             e.g. "scripts/vitae/verify/letter.py"
#   MUTATION_GATE_TIMEOUT     wall-clock seconds per module before it is reported "timeout" (default 900)
#   MUTATION_GATE_CHILDREN    mutmut --max-children                           (default 4)
#   MUTATION_GATE_MULT        mutmut timeout_multiplier per mutant            (default 5; mutmut's own is 15)
#
# Setup (once): python3.11 -m venv ~/.cache/vitae-mut311 &&
#   ~/.cache/vitae-mut311/bin/pip install mutmut==3.8.1 pytest pytest-xdist hypothesis==6.170.23 pikepdf pypdfium2 typst
# Why a 3.11 venv: mutmut deadlocks on the 3.15 fork. Why a copy: mutmut writes mutants/ and needs
# src/vitae, the repo keeps scripts/vitae; the copy lives in a mktemp dir and is deleted on exit.
# Why a wall-clock limit: mutmut's per-mutant timeout is a CPU-time limit (RLIMIT_CPU, SIGXCPU), so a
# mutant that sleeps or blocks at 0 % CPU never trips it and the whole run hangs.
set -euo pipefail

threshold=${MUTATION_GATE_THRESHOLD:-85}
venv=${MUTATION_GATE_VENV:-$HOME/.cache/vitae-mut311}
wall=${MUTATION_GATE_TIMEOUT:-900}
children=${MUTATION_GATE_CHILDREN:-4}
mult=${MUTATION_GATE_MULT:-5}

repo=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo"

mutmut_bin=$venv/bin/mutmut
if [ ! -x "$mutmut_bin" ] || [ ! -x "$venv/bin/python" ]; then
  echo "mutation_gate: venv $venv missing or without mutmut. Install: python3.11 -m venv $venv && $venv/bin/pip install mutmut==3.8.1 pytest pytest-xdist hypothesis==6.170.23 pikepdf pypdfium2 typst" >&2
  exit 2
fi
case $("$venv/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])') in
  3.11) ;;
  *) echo "mutation_gate: $venv is not Python 3.11 (mutmut deadlocks on newer forks)" >&2; exit 2 ;;
esac

if [ -n "${MUTATION_GATE_MODULES:-}" ]; then
  read -r -a modules <<<"$MUTATION_GATE_MODULES"
else
  tag=$(git describe --tags --abbrev=0) || { echo "mutation_gate: no tag to compare with" >&2; exit 2; }
  mapfile -t modules < <({ git diff --name-only --diff-filter=d "$tag" -- scripts/vitae; git ls-files --others --exclude-standard -- scripts/vitae; } |
    sort -u | grep -E '^scripts/vitae/.*\.py$' | grep -v '/__init__\.py$' || true)
  echo "mutation_gate: ${#modules[@]} changed module(s) since $tag"
fi
if [ "${#modules[@]}" -eq 0 ]; then
  echo "mutation_gate: nothing to mutate"
  exit 0
fi

scratch=$(mktemp -d "${TMPDIR:-/tmp}/vitae-mutgate.XXXXXX")
mut_pid=
# mutmut runs under setsid, so mut_pid is also its process-group id: signal the negative pid to reach the whole tree.
kill_tree() {
  [ -n "$mut_pid" ] || return 0
  kill -TERM -- "-$mut_pid" 2>/dev/null || true
  for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 -- "-$mut_pid" 2>/dev/null || break; sleep 0.3; done
  kill -KILL -- "-$mut_pid" 2>/dev/null || true
  wait "$mut_pid" 2>/dev/null || true
  mut_pid=
}
# shellcheck disable=SC2329  # called by the EXIT trap
cleanup() {
  trap - EXIT INT TERM
  kill_tree
  [ -n "${MUTATION_GATE_KEEP:-}" ] && { echo "kept $scratch" >&2; return; }
  rm -rf "$scratch"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

work=$scratch/repo
mkdir "$work"
tar -C "$repo" --exclude=.git --exclude=__pycache__ --exclude=.mypy_cache --exclude=.ruff_cache --exclude=.pytest_cache \
  --exclude=mutants --exclude=.hypothesis --exclude=.notes --exclude=.claude -cf - . | tar -C "$work" -xf -
ln -s scripts "$work/src"
# some unit tests call `git ls-files`: the copy needs to be a repository (scratch only, nothing is committed)
git -C "$work" init -q && git -C "$work" add -A
# Replace the repo's [tool.mutmut] (the last table) by the gate's own.
awk '/^\[tool\.mutmut\]/{exit} {print}' "$repo/pyproject.toml" >"$work/pyproject.toml"

# mutmut only copies what also_copy lists into mutants/: every top-level entry (tests read README.md, docs, ...)
also=
for e in "$work"/* "$work"/.github; do
  n=$(basename "$e")
  [ -e "$e" ] || continue
  [ -d "$e" ] && n=$n/
  also="$also\"$n\", "
done
also="[${also%, }]"

fail=0 stalled=0 failed_mods=() stalled_mods=()
printf '%-44s %12s %7s  %s\n' module killed/total rate verdict
for mod in "${modules[@]}"; do
  rel=src/${mod#scripts/}
  [ -f "$work/$mod" ] || { echo "mutation_gate: $mod not found" >&2; exit 2; }
  rm -rf "$work/mutants"
  # tests/unit files that name the module (dotted path or bare name); none -> the whole of tests/unit
  base=$(basename "$mod" .py)
  dotted=$(sed -e 's|^scripts/||' -e 's|\.py$||' -e 's|/|.|g' <<<"$mod")
  # import path forms first (a bare basename like `cv` or `declared` also names unrelated tests), basename as fallback
  parent=${dotted%.*}
  esc() { printf '%s' "${1//./\\.}"; }
  imp="$(esc "$dotted")\\b|from $(esc "$parent") import [^#]*\\b$base\\b"
  case $parent in *.*) imp="$imp|$(esc "${parent##*.}.$base")\\b" ;; esac   # verify.declared
  mapfile -t sel < <(cd "$work" && grep -lE "$imp" tests/unit/test_*.py 2>/dev/null | sort || true)
  [ "${#sel[@]}" -gt 0 ] || mapfile -t sel < <(cd "$work" && grep -lE "\\b$base\\b" tests/unit/test_*.py 2>/dev/null | sort || true)
  [ "${#sel[@]}" -gt 0 ] || sel=(tests/unit)
  selection=$(printf '"%s", ' "${sel[@]}")
  selection="[${selection%, }]"
  {
    awk '/^\[tool\.mutmut\]/{exit} {print}' "$work/pyproject.toml"
    cat <<EOF
[tool.mutmut]
source_paths = ["$rel"]
pytest_add_cli_args_test_selection = $selection
pytest_add_cli_args = ["-p", "no:xdist", "-p", "no:cacheprovider"]
also_copy = $also
max_stack_depth = 8
timeout_multiplier = $mult
EOF
  } >"$work/pyproject.new"
  mv "$work/pyproject.new" "$work/pyproject.toml"

  log=$scratch/run.log
  rc=0
  # own session so the whole mutmut tree can be killed on the wall-clock limit, nothing else
  (cd "$work" && exec setsid timeout --signal=TERM --kill-after=20 "$wall" \
    env PATH="$venv/bin:$PATH" "$mutmut_bin" run --max-children "$children") >"$log" 2>&1 &
  mut_pid=$!
  wait "$mut_pid" || rc=$?
  kill_tree   # stragglers (forked workers that outlived the group leader) die with the group
  if [ "$rc" -eq 124 ] || [ "$rc" -eq 137 ]; then
    stalled=1 stalled_mods+=("$mod")
    kill_tree
    printf '%-44s %12s %7s  %s\n' "$mod" - - "timeout (> ${wall}s; mutmut workers stalled)"
    continue
  fi
  res=$(cd "$work" && "$mutmut_bin" results --all true 2>/dev/null || true)
  total=$(grep -c ': ' <<<"$res" || true)
  killed=$(grep -cE ': (killed|timeout)$' <<<"$res" || true)
  skipped=$(grep -cE ': (skipped|no tests|not checked)$' <<<"$res" || true)
  denom=$((total - skipped))
  if [ "$denom" -le 0 ]; then
    printf '%-44s %12s %7s  %s\n' "$mod" "0/0" - "error (no mutants; see log below)"
    tail -n 15 "$log" >&2
    fail=1 failed_mods+=("$mod")
    continue
  fi
  pct=$((killed * 1000 / denom))
  rate=$((pct / 10)).$((pct % 10))
  if [ "$pct" -ge $((threshold * 10)) ]; then verdict=ok; else verdict="FAIL (< ${threshold} %)"; fail=1; failed_mods+=("$mod"); fi
  printf '%-44s %12s %6s%%  %s\n' "$mod" "$killed/$denom" "$rate" "$verdict"
  grep -E ': survived$' <<<"$res" | head -n 5 | sed 's/^/    survivor: /' || true
done

[ "$fail" -eq 1 ] && echo "mutation_gate: below threshold or no result: ${failed_mods[*]}" >&2
[ "$stalled" -eq 1 ] && echo "mutation_gate: stalled: ${stalled_mods[*]}" >&2
[ "$fail" -eq 1 ] && exit 1
[ "$stalled" -eq 1 ] && exit 3
exit 0
