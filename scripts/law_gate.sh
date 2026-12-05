#!/usr/bin/env bash
set -uo pipefail

# ==============================================================================
# law_gate.sh - HIC Law Art. 8 blocking criteria, checked before Closure
# ==============================================================================
# Usage: ./law_gate.sh [project-dir]
# Set HIC_DB_CORE=1 when the Plan declares the database layer as the core of the
# Spec (Art. 4.2); database patterns are then not reported.
# Heuristic scan: it reports, a person or agent decides. Exit 1 on any finding.

DIR="${1:-.}"
cd "$DIR"

problems=0
fail() { echo "FAIL: $1"; problems=$((problems + 1)); }

# 1. TEST_SURFACE.md is ignored and not tracked (Art. 2.1, Step 4)
if [[ ! -f .gitignore ]] || ! grep -qx 'TEST_SURFACE.md' .gitignore; then
  fail ".gitignore does not list TEST_SURFACE.md"
fi
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && [[ -n "$(git ls-files TEST_SURFACE.md)" ]]; then
  fail "TEST_SURFACE.md is tracked by git (must be transient)"
fi

# 2. Transient surface must be gone at Closure (Art. 8.1)
if [[ -f TEST_SURFACE.md ]]; then
  echo "NOTE: TEST_SURFACE.md still exists. Fine before Closure; it must be cleaned by archive_and_close.sh."
fi

# 3. Forbidden patterns in test sources
TEST_FILES="$(find . \( -path ./node_modules -o -path ./target -o -path ./build -o -path ./dist -o -path ./.git \) -prune -o -type f \
  \( -path '*/src/test/*' -o -path '*/__tests__/*' -o -name '*.test.*' -o -name '*.spec.*' -o -name 'test_*.py' -o -name '*_test.py' \) -print 2>/dev/null)"

scan() { # $1 = description, $2 = extended regex
  if [[ -z "$TEST_FILES" ]]; then return; fi
  local hits
  hits="$(echo "$TEST_FILES" | xargs grep -lE "$2" 2>/dev/null | head -20)"
  if [[ -n "$hits" ]]; then
    fail "$1 (HIC Law):"
    echo "$hits" | sed 's/^/        /'
  fi
}

scan "Nested or interdependent tests (Art. 2.4)" '@Nested|^[[:space:]]{2,}describe\('
if [[ "${HIC_DB_CORE:-0}" != "1" ]]; then
  scan "Database in tests (Art. 4)" 'Testcontainers|jdbc:h2|jdbc:sqlite|@DataJpaTest|@AutoConfigureTestDatabase|EmbeddedDatabase|sqlite3\.connect|flyway.*clean'
fi
scan "Full application context or E2E inside a language runner (Art. 5.1)" '@SpringBootTest|@WebMvcTest|TestRestTemplate|WebTestClient|playwright|cypress'

# 4. Build scripts must not run tests (Art. 6.1)
if [[ -f package.json ]]; then
  build_script="$(python3 -c 'import json;print(json.load(open("package.json")).get("scripts",{}).get("build",""))' 2>/dev/null || true)"
  if echo "$build_script" | grep -Eqi '(vitest|jest|mocha|playwright|cypress|npm +(run +)?test)'; then
    fail "package.json build script runs tests: $build_script"
  fi
fi

# 5. Chain specs respect the 3 actors rule (Art. 5.3)
while IFS= read -r spec; do
  [[ -z "$spec" ]] && continue
  count="$(python3 -c 'import json,sys;print(len(json.load(open(sys.argv[1])).get("actors",[])))' "$spec" 2>/dev/null || echo 0)"
  if [[ "$count" -gt 3 ]]; then
    fail "Chain spec $spec has $count actors (max 3, Art. 5.3)"
  fi
done < <(find . \( -path ./node_modules -o -path ./.git \) -prune -o -type f -name '*chain*spec*.json' -print 2>/dev/null)

if [[ "$problems" -eq 0 ]]; then
  echo "HIC Law gate: clean."
  exit 0
fi
echo "HIC Law gate: $problems finding(s). Remove them before Closure (Art. 8.2)."
exit 1
