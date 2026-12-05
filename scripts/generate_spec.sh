#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# generate_spec.sh - Scaffolds Plan and Technical Spec for a new Task
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEMPLATES_DIR="$SKILL_ROOT/templates"

MODE="${1:-both}" # plan | spec | both | surface
MAIN_ISSUE_ID="${2:-}"
SLUG="${3:-}"
TITLE="${4:-Feature Initiative}"

if [[ -z "$MAIN_ISSUE_ID" || -z "$SLUG" ]]; then
  echo "Usage: ./generate_spec.sh <mode: plan|spec|both|surface> <main-issue-id> <slug> [title]"
  echo "Example: ./generate_spec.sh both 204 repo-scanner-fanout 'Multi-Repo Fanout Scanner'"
  exit 1
fi

PLANS_DIR=".claude/plans"
mkdir -p "$PLANS_DIR"

TODAY="$(date +%Y-%m-%d)"
CURRENT_BRANCH="$(git branch --show-current 2>/dev/null || echo "feature/issue-${MAIN_ISSUE_ID}-${SLUG}")"

generate_plan() {
  local target_file="$PLANS_DIR/PLAN-${MAIN_ISSUE_ID}-${SLUG}.md"
  if [[ -f "$target_file" ]]; then
    echo "⚠️ Plan file already exists: $target_file"
  else
    echo "📝 Generating Plan: $target_file"
    sed -e "s/<MAIN_ISSUE_ID>/$MAIN_ISSUE_ID/g" \
        -e "s/<SLUG>/$SLUG/g" \
        -e "s/<Title>/$TITLE/g" \
        -e "s|<branch-name>|$CURRENT_BRANCH|g" \
        -e "s/<YYYY-MM-DD>/$TODAY/g" \
        "$TEMPLATES_DIR/PLAN_TEMPLATE.md" > "$target_file"
    echo "✅ Plan generated at $target_file"
  fi
}

generate_spec() {
  local target_file="$PLANS_DIR/SPEC-${MAIN_ISSUE_ID}-${SLUG}.md"
  if [[ -f "$target_file" ]]; then
    echo "⚠️ Spec file already exists: $target_file"
  else
    echo "📋 Generating Technical Spec: $target_file"
    sed -e "s/<MAIN_ISSUE_ID>/$MAIN_ISSUE_ID/g" \
        -e "s/<SLUG>/$SLUG/g" \
        -e "s/<Title>/$TITLE/g" \
        -e "s|<branch-name>|$CURRENT_BRANCH|g" \
        -e "s/<YYYY-MM-DD>/$TODAY/g" \
        "$TEMPLATES_DIR/SPEC_TEMPLATE.md" > "$target_file"
    echo "✅ Spec generated at $target_file"
  fi
}

generate_surface() {
  # HIC Law Art. 2: transient, one Spec only, overwritten at the start of the Spec's validation.
  local target_file="TEST_SURFACE.md"
  local run_id="SPEC-${MAIN_ISSUE_ID}-${SLUG}"
  echo "🧪 Generating transient $target_file (overwrites any previous Spec surface)"
  sed -e "s/<RUN_ID>/$run_id/g" \
      -e "s/<MAIN_ISSUE_ID>/$MAIN_ISSUE_ID/g" \
      -e "s/<SLUG>/$SLUG/g" \
      "$TEMPLATES_DIR/TEST_SURFACE_TEMPLATE.md" > "$target_file"
  touch .gitignore
  for entry in "TEST_SURFACE.md" "summary-input.json"; do
    if ! grep -qx "$entry" .gitignore; then
      echo "$entry" >> .gitignore
      echo "🔒 Added $entry to .gitignore"
    fi
  done
  echo "✅ Surface generated. Fill Class -> Method -> ordered tests, then run scripts/law_gate.sh."
}

case "$MODE" in
  surface)
    generate_surface
    exit 0
    ;;
  plan)
    generate_plan
    ;;
  spec)
    generate_spec
    ;;
  both)
    generate_plan
    generate_spec
    ;;
  *)
    echo "Unknown mode: $MODE (use plan, spec, both, or surface)"
    exit 1
    ;;
esac

echo ""
echo "🚀 Next Step: Customize $PLANS_DIR/SPEC-${MAIN_ISSUE_ID}-${SLUG}.md with your contracts,"
echo "then run './generate_spec.sh surface $MAIN_ISSUE_ID $SLUG' and declare the test surface (Phase 3, HIC Law) before writing code!"
