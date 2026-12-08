#!/usr/bin/env bash
# Explicit promotion for the qualified fork commit. --check only reads GitHub and GHCR.
set -euo pipefail

mode=${1:-}
approved_sha=${2:-}
if [[ $# != 2 || ! "$mode" =~ ^--(check|publish)$ || ! "$approved_sha" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Usage: $0 --check|--publish APPROVED_FULL_COMMIT_SHA" >&2
    exit 2
fi

fork=ErikT80/emhass
repository=erikt80/emhass
image="ghcr.io/$repository"
release=v0.20.0-ems1
previous=v0.18.10-ems1
previous_digest=sha256:b8f579547f3aa9898c12fc27ea13b33584ebec36bab66bd539d8ffbd8499f9d3
registry="https://ghcr.io/v2/$repository"
manifest_types=application/vnd.oci.image.index.v1+json,application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.docker.distribution.manifest.v2+json
checkout=$(git rev-parse --show-toplevel)
cd "$checkout"

require_qualified_checkout() {
    test "$(git rev-parse HEAD)" = "$approved_sha"
    test -z "$(git status --porcelain --untracked-files=normal)"
    test "$(gh pr view 1 -R "$fork" --json headRefOid --jq .headRefOid)" = "$approved_sha"
    test "$(awk '$1 == "version:" {print $2}' emhass-thermal-test/config.yaml)" = "$release"
    test "$(python3 -c 'from pathlib import Path; exec(Path("src/emhass/__init__.py").read_text()); print(__version__)')" = "0.20.0+ems1"
    test "$(gh run list -R "$fork" --workflow validate-emhass-ems.yml \
        --branch validation/emhass-v0.20.0-ems1 --event push --commit "$approved_sha" \
        --status success --limit 1 --json headSha --jq '.[0].headSha')" = "$approved_sha"
    for workflow in publish_docker.yaml publish_docker-test.yaml publish_emhass_thermal_test.yml trigger-addon.yaml; do
        test "$(gh api "repos/$fork/actions/workflows/$workflow" --jq .state)" = disabled_manually
    done
}

read_token() {
    curl --silent --show-error --fail --max-time 30 --get https://ghcr.io/token \
        --data-urlencode service=ghcr.io --data-urlencode "scope=repository:$repository:pull" |
        jq -er '.token'
}

require_unused_tag() {
    local tag=$1 status
    status=$(curl --silent --show-error --max-time 30 --output /dev/null --write-out '%{http_code}' \
        --header "Authorization: Bearer $read_access" --header "Accept: $manifest_types" \
        "$registry/manifests/$tag")
    if [[ "$status" != 404 ]]; then
        printf 'Refusing to write %s:%s. Registry returned HTTP %s, expected 404.\n' \
            "$image" "$tag" "$status" >&2
        exit 1
    fi
}

require_previous_image() {
    local digest
    digest=$(curl --silent --show-error --fail --max-time 30 --head \
        --header "Authorization: Bearer $read_access" --header "Accept: $manifest_types" \
        "$registry/manifests/$previous" |
        awk 'tolower($1) == "docker-content-digest:" {gsub(/\r/, "", $2); print $2}')
    test "$digest" = "$previous_digest"
}

require_qualified_checkout
read_access=$(read_token)
require_previous_image
require_unused_tag "$release"
if [[ "$mode" == --check ]]; then
    printf '%s is qualified and %s:%s is available. Production digest verified.\n' \
        "$approved_sha" "$image" "$release"
    exit 0
fi

# The operator supplies registry write access via Docker login on this host.
# This prevents concurrent runs under this release procedure on the same host.
exec 9>"${TMPDIR:-/tmp}/emhass-ems1-publish.lock"
flock -n 9
build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT
git archive "$approved_sha" | tar -xf - -C "$build_dir"
local_tag="emhass-ems-local:$(openssl rand -hex 16)"
declare -A image_ids
for arch in amd64 arm64; do
    target_arch=$arch
    if [[ "$arch" == arm64 ]]; then target_arch=aarch64; fi
    docker buildx build --platform "linux/$arch" --load \
        --build-arg "TARGETARCH=$target_arch" --build-arg "BUILD_VERSION=$release" \
        --label "org.opencontainers.image.source=https://github.com/$fork" \
        --label "org.opencontainers.image.revision=$approved_sha" \
        -t "$local_tag-$arch" "$build_dir"
    image_ids[$arch]=$(docker image inspect --format '{{.Id}}' "$local_tag-$arch")
    bash "$build_dir/.github/scripts/smoke_emhass_thermal_test.sh" "${image_ids[$arch]}"
done

require_qualified_checkout
read_access=$(read_token)
require_previous_image
require_unused_tag "$release"
refs=()
for arch in amd64 arm64; do
    staging="tested-${approved_sha:0:12}-$arch-$(openssl rand -hex 16)"
    require_unused_tag "$staging"
    docker tag "${image_ids[$arch]}" "$image:$staging"
    docker push "$image:$staging"
    digest=$(docker buildx imagetools inspect --format '{{json .Manifest.Digest}}' "$image:$staging" | jq -er .)
    [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]
    refs+=("$image@$digest")
done

require_previous_image
require_unused_tag "$release"
docker buildx imagetools create --tag "$image:$release" "${refs[@]}"
require_previous_image
docker buildx imagetools inspect "$image:$release"
