#!/usr/bin/env bash
# Create and push a UTC date-time release tag (vYYYY.MM.DD-HHMMSS) to trigger the Android APK release workflow.
set -euo pipefail

DRY_RUN=false
ALLOW_DIRTY=false
MESSAGE=""
REMOTE="origin"

usage() {
  cat <<'EOF'
Usage: scripts/tag-release.sh [options]

Options:
  --dry-run        Print the tag and commands without creating or pushing the tag
  --allow-dirty    Allow tagging even if the working tree has uncommitted changes
  -m <message>     Custom annotated tag message (default: "Release <tag>")
  --remote <name>  Git remote to push the tag to (default: origin)
  -h, --help       Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --allow-dirty)
      ALLOW_DIRTY=true
      shift
      ;;
    -m)
      [[ $# -ge 2 ]] || { echo "Error: -m requires a message argument" >&2; exit 1; }
      MESSAGE="$2"
      shift 2
      ;;
    --remote)
      [[ $# -ge 2 ]] || { echo "Error: --remote requires a remote name" >&2; exit 1; }
      REMOTE="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ "$ALLOW_DIRTY" != "true" ]] && [[ -n "$(git status --porcelain)" ]]; then
  echo "Error: working tree is not clean. Commit or stash changes first (or pass --allow-dirty)." >&2
  exit 1
fi

TAG="v$(date -u +%Y.%m.%d-%H%M%S)"
TAG_MSG="${MESSAGE:-Release ${TAG}}"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[dry-run] Would create tag: ${TAG} (message: ${TAG_MSG})"
  echo "[dry-run] Would run: git tag -a \"${TAG}\" -m \"${TAG_MSG}\""
  echo "[dry-run] Would run: git push \"${REMOTE}\" \"refs/tags/${TAG}\""
  exit 0
fi

git tag -a "${TAG}" -m "${TAG_MSG}"
git push "${REMOTE}" "refs/tags/${TAG}"

echo ""
echo "Pushed release tag ${TAG} to ${REMOTE}."
echo "GitHub Actions will build the native Android APK and publish GitHub Release ${TAG}."
