#!/usr/bin/env bash
# Copyright 2026 The Buildish Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Decide whether a component branch changed since the site was last published.
#
# Usage: site-sources-changed.sh STATE_FILE
#
# STATE_FILE holds one "<repository> <branch> <sha>" line per source. The script
# rewrites it only when the site has to be published. A new commit on `main`
# counts once its "Required Checks" succeeded; `versioned-docs` has no CI.
set -euo pipefail

state_file="$1"
owner=buildish-tooling

# Keep in sync with the checkouts in .github/actions/build-site/action.yml.
sources=(
  "buildish-atr-maven-bundle main"
  "buildish-atr-maven-bundle versioned-docs"
  "buildish-mammoth-cache main"
  "buildish-mammoth-cache versioned-docs"
  "buildish-no-gradle-wrapper-jar main"
  "buildish-release-tooling main"
  "buildish-release-tooling versioned-docs"
  "buildish-site-pipeline main"
)

checks_succeeded() {
  local result
  # An unreadable result must fail the run, or changes would stay unpublished unnoticed.
  result="$(gh api --method GET "repos/$owner/$1/commits/$2/check-runs" \
    -f check_name='Required Checks' --jq 'any(.check_runs[]; .conclusion == "success")')" || exit 1
  [[ "$result" == true ]]
}

changed=false
current=""
for source in "${sources[@]}"; do
  read -r repository branch <<< "$source"
  sha="$(git ls-remote --exit-code "https://github.com/$owner/$repository" "refs/heads/$branch" | cut -f1)"
  current+="$source $sha"$'\n'
  if [[ -f "$state_file" ]] && grep -qxF "$source $sha" "$state_file"; then
    continue
  fi
  if [[ "$branch" == main ]] && ! checks_succeeded "$repository" "$sha"; then
    echo "$source: $sha is new, but its required checks have not succeeded"
    continue
  fi
  echo "$source: $sha is new"
  changed=true
done

if [[ "$changed" == true ]]; then
  printf '%s' "$current" > "$state_file"
fi
echo "changed=$changed" >> "${GITHUB_OUTPUT:-/dev/stdout}"
