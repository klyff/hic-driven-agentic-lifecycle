#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# build_standalone.sh - HIC Law Art. 6: build with every test turned off
# ==============================================================================
# Usage: ./build_standalone.sh <backend|frontend> [project-dir]
# The build compiles (and type-checks) the code, including test sources for the
# backend, but never executes a test. Tests run later, from TEST_SURFACE.md.

TARGET="${1:-}"
DIR="${2:-.}"

if [[ -z "$TARGET" ]]; then
  echo "Usage: ./build_standalone.sh <backend|frontend> [project-dir]"
  exit 1
fi

cd "$DIR"

case "$TARGET" in
  backend)
    if [[ -f pom.xml ]]; then
      echo "Standalone backend build (Maven, tests off)..."
      mvn -B -q -DskipTests package
    elif [[ -x ./gradlew ]]; then
      echo "Standalone backend build (Gradle, tests off)..."
      ./gradlew build -x test
    else
      echo "Error: no pom.xml or gradlew found in $(pwd)."
      exit 1
    fi
    ;;
  frontend)
    if [[ ! -f package.json ]]; then
      echo "Error: no package.json found in $(pwd)."
      exit 1
    fi
    BUILD_SCRIPT="$(python3 -c 'import json;print(json.load(open("package.json")).get("scripts",{}).get("build",""))')"
    if [[ -z "$BUILD_SCRIPT" ]]; then
      echo "Error: package.json has no 'build' script."
      exit 1
    fi
    if echo "$BUILD_SCRIPT" | grep -Eqi '(vitest|jest|mocha|playwright|cypress|npm +(run +)?test|pytest)'; then
      echo "Error (Art. 6.1): the 'build' script runs tests: $BUILD_SCRIPT"
      echo "Separate it so the build is standalone, then run again."
      exit 1
    fi
    echo "Standalone frontend build (tests off)..."
    npm run build
    ;;
  *)
    echo "Unknown target: $TARGET (use backend or frontend)"
    exit 1
    ;;
esac

echo "Build Gate: PASSED. Set 'Build Gate' to PASSED in TEST_SURFACE.md, then run scripts/run_surface.py."
