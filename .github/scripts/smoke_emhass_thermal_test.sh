#!/usr/bin/env bash
set -euo pipefail

image=${1:?Specify the test image}
temp=$(mktemp -d)
container=
cleanup() {
    if [[ -n "$container" ]]; then
        docker rm -f "$container" >/dev/null
    fi
    rm -rf "$temp"
}
trap cleanup EXIT

token=$(openssl rand -hex 32)
printf '{"emhass_api_token":"%s","data_path":"/data","config_path":"/config/config.json"}\n' "$token" > "$temp/options.json"
mkdir "$temp/config" "$temp/data"
printf "obsolete pickle sentinel\n" > "$temp/data/params.pkl"
printf "obsolete pickle sentinel\n" > "$temp/data/injection_dict.pkl"
existing_config='{"optimization_time_step":15}'
printf '%s\n' "$existing_config" > "$temp/config/config.json"
container=$(docker run --detach --network none \
    --env SUPERVISOR_TOKEN=isolated-test-supervisor \
    --mount "type=bind,source=$temp/data,target=/data" \
    --mount "type=bind,source=$temp/options.json,target=/data/options.json,readonly" \
    --mount "type=bind,source=$temp/config,target=/config" \
    "$image")

if ! docker exec -i "$container" python - <<'PY'
import json
import stat
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

with open("/data/options.json") as stream:
    token = json.load(stream)["emhass_api_token"]


def request(port, token=None, path="/get-config/defaults"):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    req = Request(f"http://127.0.0.1:{port}{path}", headers=headers)
    try:
        with urlopen(req, timeout=2) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, None


for _ in range(60):
    try:
        response = request(5000)
        break
    except (URLError, TimeoutError):
        time.sleep(1)
else:
    raise SystemExit("EMHASS API listener did not start")

assert response[0] == 401, response[0]
assert request(5000, "wrong-token")[0] == 401
status, defaults = request(5000, token)
assert status == 200, status
assert defaults["set_battery_fleet_exclusive_direction"] is False
status, config = request(5000, token, "/get-config")
assert status == 200, status
assert config["optimization_time_step"] == 15
assert request(8099, token)[0] == 403  # a non-Supervisor TCP peer
for name in ("params.json", "data_signing.key"):
    path = Path("/data") / name
    assert path.is_file() and path.stat().st_size > 0, name
    assert stat.S_IMODE(path.stat().st_mode) == 0o600, name
assert isinstance(json.loads(Path("/data/params.json").read_text())["params"], dict)
assert not Path("/data/params.pkl").exists()
assert not Path("/data/injection_dict.pkl").exists()
print("Verified bearer authentication, fleet default, config, ingress and private-state migration")
PY
then
    docker logs "$container"
    exit 1
fi
test "$(cat "$temp/config/config.json")" = "$existing_config"

key_before=$(docker exec "$container" sha256sum /data/data_signing.key)
docker restart "$container" >/dev/null
docker exec -i "$container" python - <<'PY'
import json
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
with open("/data/options.json") as stream:
    token = json.load(stream)["emhass_api_token"]
for _ in range(60):
    try:
        req = Request("http://127.0.0.1:5000/get-config", headers={"Authorization": f"Bearer {token}"})
        with urlopen(req, timeout=2) as response:
            assert response.status == 200
        break
    except (URLError, TimeoutError):
        time.sleep(1)
else:
    raise SystemExit("API failed to restart")
PY
test "$(docker exec "$container" sha256sum /data/data_signing.key)" = "$key_before"

# Use a second app instance inside the network-isolated container and a loopback
# Home Assistant fixture. The add-on configuration and private data above stay intact.
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
docker exec -i --env "EXPECTED_EMHASS_VERSION=${EXPECTED_EMHASS_VERSION:-0.20.0+ems1}" "$container" python - < "$script_dir/../../scripts/smoke_ems_native.py"
