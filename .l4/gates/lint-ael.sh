#!/bin/sh
# Lint gate (gates.lint in .l4/config.yaml): `ael check`, the import boundaries in .ael/system.k (AEL phase 1 trial,
# started 2026-12-15). The binary comes from the setup gate .l4/gates/setup-ael.sh. The check runs offline, makes no
# model call, and writes only its compile cache under $HOME and its report to .l4-out/.
#
# Phase 1 is narrow on purpose. The gate fails only on:
# - a broken import boundary (arch/forbidden-dep), which the code can fix;
# - an uncommitted edit of .ael/ (exit 3, spec/readonly). An L4 step never changes .ael/ (L4 puts .ael/** back,
#   tdd.extra_gate_config_globs), so there is no --allow-spec-edit.
# Every other outcome prints a warning and passes: a missing binary, an AEL error (exit 2 or 70), and every other
# rule (bind/unowned-file for a new folder, for example), none of which the code under test can fix.
R=$PWD
A="$R/.l4-out/bin/ael"
OUT="$R/.l4-out/ael-check.ndjson"
if [ ! -x "$A" ]; then
  echo "lint-ael: WARNING: $A is missing (see the setup-ael log); the AEL check did not run" >&2
  exit 0
fi
mkdir -p "$R/.l4-out"
AEL_NO_DAEMON=1 "$A" check --ndjson >"$OUT" 2>"$OUT.err"
s=$?
case $s in
  0)
    echo "lint-ael: ael check passed"
    exit 0 ;;
  3)
    AEL_NO_DAEMON=1 "$A" check >&2
    echo "lint-ael: .ael/ differs from HEAD (spec/readonly). Only a person or the owner's delegate changes .ael/, in a commit of its own." >&2
    exit 3 ;;
  1)
    if grep -q '"rule":"arch/forbidden-dep"' "$OUT"; then
      AEL_NO_DAEMON=1 "$A" check >&2
      echo "lint-ael: the code imports across a boundary that .ael/system.k forbids. Remove that import as each finding's fix line says; .ael/ is not the step's to change." >&2
      exit 1
    fi
    echo "lint-ael: WARNING: ael check found only rules that this gate does not enforce in phase 1 (passing):" >&2
    grep -o '"rule":"[^"]*"' "$OUT" | sort | uniq -c >&2
    exit 0 ;;
  *)
    echo "lint-ael: WARNING: ael failed with exit $s, a problem of the tool or its setup, not of the code; passing" >&2
    head -5 "$OUT.err" >&2
    exit 0 ;;
esac
