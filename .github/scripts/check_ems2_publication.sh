#!/usr/bin/env bash
set -euo pipefail
sha=${1:?approved commit}
mode=${2:-}
repo=ErikT80/emhass
registry=https://ghcr.io/v2/erikt80/emhass
accept=application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.v2+json
test "$(git rev-parse HEAD)" = "$sha"
test "$(awk '$1 == "version:" {print $2}' emhass-thermal-test/config.yaml)" = v0.20.0-ems2
test "$(python3 -c 'from pathlib import Path; exec(Path("src/emhass/__init__.py").read_text()); print(__version__)')" = "0.20.0+ems2"
test "$(gh pr view 5 -R "$repo" --json state,mergeCommit --jq '.state + ":" + .mergeCommit.oid')" = "MERGED:f675a4b90bfd389f5b7cc36abecfd4d9a9e40dbc"
case "$(gh api "repos/$repo/compare/f675a4b90bfd389f5b7cc36abecfd4d9a9e40dbc...$sha" --jq .status)" in
  ahead|identical) ;;
  *) exit 1 ;;
esac
for workflow in publish_docker.yaml publish_docker-test.yaml publish_emhass_thermal_test.yml trigger-addon.yaml; do
  test "$(gh api "repos/$repo/actions/workflows/$workflow" --jq .state)" = disabled_manually
done
read_access=$(curl -fsS --max-time 30 --get https://ghcr.io/token --data-urlencode service=ghcr.io --data-urlencode scope=repository:erikt80/emhass:pull | jq -er .token)
previous_digest=$(curl -fsS --max-time 30 --head -H "Authorization: Bearer $read_access" -H "Accept: $accept" "$registry/manifests/v0.20.0-ems1" | awk 'tolower($1) == "docker-content-digest:" {gsub(/\r/, "", $2); print $2}')
test "$previous_digest" = sha256:6507b41f4ad5722bc338d2138c69f1cd1f643540778d550ef82446f973142b0f
if [[ "$mode" != --after-publish ]]; then
  status=$(curl -sS --max-time 30 -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $read_access" -H "Accept: $accept" "$registry/manifests/v0.20.0-ems2")
  test "$status" = 404
  tag_status=0
  git ls-remote --exit-code --tags https://github.com/ErikT80/emhass.git refs/tags/v0.20.0-ems2 || tag_status=$?
  test "$tag_status" = 2
fi
echo "Qualified source and preserved ems1 digest verified."
