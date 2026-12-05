#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# preflight_git.sh - Git Workspace Hygiene and Feature Branch Provisioner
# ==============================================================================

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "❌ Error: Current directory is not a Git repository."
  exit 1
fi

BRANCH_TYPE="${1:-feature}" # feature | fix | chore | refactor
ISSUE_ID="${2:-}"
SLUG="${3:-}"

if [[ -z "$ISSUE_ID" || -z "$SLUG" ]]; then
  echo "Usage: ./preflight_git.sh <branch-type> <issue-id> <slug>"
  echo "Example: ./preflight_git.sh feature 142 multi-repo-scan"
  exit 1
fi

# 1. Check clean workspace
if [[ -n "$(git status --porcelain)" ]]; then
  echo "❌ Error: Working tree contains uncommitted changes."
  echo "Please stash or commit your changes before executing preflight."
  git status -s
  exit 1
fi

# 2. Determine base branch (dev or develop)
BASE_BRANCH="dev"
if ! git rev-parse --verify origin/dev >/dev/null 2>&1; then
  if git rev-parse --verify origin/develop >/dev/null 2>&1; then
    BASE_BRANCH="develop"
  else
    BASE_BRANCH="main"
  fi
fi

echo "🔄 Checking out and rebasing from origin/$BASE_BRANCH..."
git checkout "$BASE_BRANCH"
git pull --rebase origin "$BASE_BRANCH"

# 3. Create target working branch
TARGET_BRANCH="${BRANCH_TYPE}/issue-${ISSUE_ID}-${SLUG}"

if git rev-parse --verify "$TARGET_BRANCH" >/dev/null 2>&1; then
  echo "⚠️ Branch '$TARGET_BRANCH' already exists locally. Switching to it..."
  git checkout "$TARGET_BRANCH"
else
  echo "🌱 Creating and checking out branch '$TARGET_BRANCH'..."
  git checkout -b "$TARGET_BRANCH"
fi

echo "✅ Pre-flight complete. Current branch: $(git branch --show-current)"
echo "Ready for Phase 1: Planning and Issue Topology."
