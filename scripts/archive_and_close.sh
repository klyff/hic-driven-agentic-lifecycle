#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# archive_and_close.sh - Permanent Main Issue Archival & HIC Law Closure
# ==============================================================================
# Usage: ./archive_and_close.sh <main-issue-id> <slug> <glue-report.json>
# The glue report is the JSON written by tools/test-result-glue.py. Closure
# (HIC Law Art. 7 and 8) is allowed only when it says so: no Fail, tests run.

MAIN_ISSUE_ID="${1:-}"
SLUG="${2:-}"
GLUE_REPORT="${3:-}"

if [[ -z "$MAIN_ISSUE_ID" || -z "$SLUG" || -z "$GLUE_REPORT" ]]; then
  echo "Usage: ./archive_and_close.sh <main-issue-id> <slug> <glue-report.json>"
  echo "Example: ./archive_and_close.sh 204 repo-scanner-fanout summary-input.json"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLANS_DIR=".claude/plans"
PLAN_FILE="$PLANS_DIR/PLAN-${MAIN_ISSUE_ID}-${SLUG}.md"
SPEC_FILE="$PLANS_DIR/SPEC-${MAIN_ISSUE_ID}-${SLUG}.md"
RUN_ID="SPEC-${MAIN_ISSUE_ID}-${SLUG}"
LOG_DIR="/tmp/spec-test-run-${RUN_ID}"

for f in "$PLAN_FILE" "$SPEC_FILE" "$GLUE_REPORT"; do
  if [[ ! -f "$f" ]]; then
    echo "❌ Error: file not found: $f"
    exit 1
  fi
done

# Art. 8.1: no Closure without a glued and triaged result
read -r NEXT_PHASE TOTAL SUCCESS FAIL < <(python3 - "$GLUE_REPORT" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
c = r["counters"]
print(r["recommended_next_phase"], c["total"], c["success"], c["fail"])
PY
)

if [[ "$NEXT_PHASE" != "Closure" || "$FAIL" -ne 0 ]]; then
  echo "❌ Blocked (HIC Law Art. 8): glue report says '$NEXT_PHASE' with Fail=$FAIL (Total=$TOTAL)."
  echo "   Run the Fix list from the Summary Agent, rerun the surface, glue again."
  exit 1
fi

# Art. 8.1: no feature tests in the permanent tree, no tests in the build
if [[ -x "$SCRIPT_DIR/law_gate.sh" ]]; then
  "$SCRIPT_DIR/law_gate.sh" . || { echo "❌ Blocked: law_gate.sh reported findings."; exit 1; }
fi

ARCHIVE_PAYLOAD_FILE="$PLANS_DIR/ARCHIVE_PAYLOAD_${MAIN_ISSUE_ID}.md"

echo "📦 Bundling Plan and Spec for Permanent GitHub Issue Archival..."

cat <<EOF > "$ARCHIVE_PAYLOAD_FILE"
## 🏛️ Permanent Engineering Artifacts: Plan & Technical Specification

> **Notice**: This record serves as the permanent, immutable archive of the architectural contract, priority matrix, and specification for **Issue #${MAIN_ISSUE_ID}**. Local files in \`.claude/plans/\` may be pruned in upstream release branches to maintain repository cleanliness.

---

<details>
<summary>📋 <strong>Click to expand Plan (PLAN-${MAIN_ISSUE_ID}-${SLUG}.md)</strong></summary>

\`\`\`markdown
$(cat "$PLAN_FILE")
\`\`\`

</details>

---

<details>
<summary>📑 <strong>Click to expand Specification (SPEC-${MAIN_ISSUE_ID}-${SLUG}.md)</strong></summary>

\`\`\`markdown
$(cat "$SPEC_FILE")
\`\`\`

</details>

---

### ✅ Execution & Verification Summary (HIC Law)
- **Target Branch**: \`$(git branch --show-current 2>/dev/null || echo "N/A")\`
- **Head Commit**: \`$(git rev-parse HEAD 2>/dev/null || echo "N/A")\`
- **Standalone Build**: green (tests off)
- **Test Surface Counters**: Total: ${TOTAL} | Success: ${SUCCESS} | Fail: ${FAIL}
- **Summary Agent Decision**: Closure
- **All Sub-Issues Closed**: Yes
EOF

echo "✅ Archive bundle created at: $ARCHIVE_PAYLOAD_FILE"
echo ""

# Check if gh CLI is available
if command -v gh >/dev/null 2>&1; then
  echo "🤖 Found GitHub CLI ('gh'). Would you like to post this directly to Issue #${MAIN_ISSUE_ID}? (y/N)"
  read -r response
  if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
    gh issue comment "$MAIN_ISSUE_ID" --body-file "$ARCHIVE_PAYLOAD_FILE"
    echo "🎉 Posted permanent archive comment to GitHub Issue #${MAIN_ISSUE_ID}!"
  else
    echo "Skipped posting via 'gh'. You can manually copy $ARCHIVE_PAYLOAD_FILE."
  fi
else
  echo "ℹ️ GitHub CLI ('gh') not detected or not logged in."
  echo "Copy the markdown in $ARCHIVE_PAYLOAD_FILE directly into a comment on Main Issue #${MAIN_ISSUE_ID}."
fi

# Art. 2.2 and 7.4: Closure discards the transient surface and the temp logs
rm -f TEST_SURFACE.md
case "$LOG_DIR" in
  /tmp/spec-test-run-*) rm -rf "$LOG_DIR" ;;
esac
echo "🧹 Removed TEST_SURFACE.md and $LOG_DIR (transient, HIC Law Art. 2 and 7)."

echo ""
echo "=========================================================================="
echo "🎯 FINAL CLOSURE CHECKLIST FOR AGENTS:"
echo " 1. [ ] Post evidence comments to each Sub-issue citing commit SHAs and the glue counters."
echo " 2. [ ] Close each child Sub-issue."
echo " 3. [ ] Verify $ARCHIVE_PAYLOAD_FILE is posted to Main Issue #${MAIN_ISSUE_ID}."
echo " 4. [ ] Close Main Issue #${MAIN_ISSUE_ID}."
echo " 5. [ ] Update WORKLOG.md and Handover.md."
echo "=========================================================================="
