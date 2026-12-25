#!/bin/sh
# Publish rack/ as it is in the last commit to the gh-pages branch, which GitHub Pages serves at
# https://cgestes.github.io/Eurorack-modules/. Run it from anywhere in the repository.
# gh-pages holds the content of rack/ and nothing else, one commit for each publication.
set -e
cd "$(git rev-parse --show-toplevel)"
git fetch --quiet origin gh-pages 2>/dev/null || true
parent=$(git rev-parse --verify --quiet origin/gh-pages || true)
if [ -n "$parent" ] && [ "$(git rev-parse "$parent^{tree}")" = "$(git rev-parse HEAD:rack)" ]; then
  echo "gh-pages already holds rack/ of $(git rev-parse --short HEAD)."
  exit 0
fi
commit=$(git commit-tree HEAD:rack ${parent:+-p "$parent"} -m "Publish the rack page at $(git rev-parse --short HEAD)")
git push origin "$commit:refs/heads/gh-pages"
echo "Published rack/ of $(git rev-parse --short HEAD). The page follows within a minute or two."
