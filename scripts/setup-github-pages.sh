#!/usr/bin/env bash
# Create the public GitHub repository, push main over SSH, and enable GitHub Pages (Actions).
set -euo pipefail

REPO_NAME="${1:-storykids}"
GH_USER="${GH_USER:-sudhirmishra}"

if ! gh auth status >/dev/null 2>&1; then
  echo "GitHub CLI is not authenticated. Please run:"
  echo "  gh auth login -h github.com"
  exit 1
fi

GH_USER="$(gh api user --jq .login)"

if ! gh repo view "${GH_USER}/${REPO_NAME}" >/dev/null 2>&1; then
  echo "==> Creating public repository ${GH_USER}/${REPO_NAME}..."
  gh repo create "${REPO_NAME}" --public \
    --description "Mobile-first multi-language interactive children's storybook platform with Story CMS and Nano Banana art"
fi

REMOTE_URL="git@github.com:${GH_USER}/${REPO_NAME}.git"
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "${REMOTE_URL}"
else
  git remote add origin "${REMOTE_URL}"
fi

echo "==> Pushing main to ${REMOTE_URL}..."
git push -u origin main

echo "==> Enabling GitHub Pages (GitHub Actions source)..."
gh api -X POST "repos/${GH_USER}/${REPO_NAME}/pages" -f build_type=workflow >/dev/null 2>&1 || \
  gh api -X PUT "repos/${GH_USER}/${REPO_NAME}/pages" -f build_type=workflow >/dev/null 2>&1 || true

echo ""
echo "Done! Watch the deployment at:"
echo "  https://github.com/${GH_USER}/${REPO_NAME}/actions"
echo "Live site (once the workflow finishes ~1 min):"
echo "  https://${GH_USER}.github.io/${REPO_NAME}/"
