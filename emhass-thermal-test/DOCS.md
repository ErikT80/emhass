# EMHASS Thermal Test — v0.20.0-ems2

`v0.20.0-ems2` adds optional discrete electrical heat-pump power levels to the EMS extensions in `v0.20.0-ems1`. This add-on uses the published multi-architecture image, not the source code on the default branch. See the [qualified release](https://github.com/ErikT80/emhass/releases/tag/v0.20.0-ems2). Continuous power remains the default; activate discrete planning only after the EMS compatibility checks.

## Upgrade and rollback prerequisites

- Preserve the existing add-on slug, port 5001, ingress port 8099 and bearer-token configuration. Back up the entire existing add-on configuration and private data, not just the image tag. Retain `v0.20.0-ems1` and its data for rollback.
- Confirm the effective saved `continual_publish` is false before starting the candidate; AppDaemon remains the sole operational writer. Runtime false is not sufficient to stop a saved-config background publisher.
- Keep `/data` persistent and private. Upstream 0.20.0 replaces `params.pkl` and `injection_dict.pkl` with private JSON and signs generated model files. If the configured `data_path` is different from `/data`, it is now input-only for CSV files. Refit native ML models if used; preserve `data_signing.key` across restarts. Roll back by restoring the pre-upgrade data backup with the previous image.
- Optional `emhass_allowed_hosts` and `emhass_frame_ancestors` configure upstream browser guards for specific trusted names/origins. Do not disable auth or use wildcard exceptions. Local IP bearer calls and Supervisor ingress must pass the smoke tests.
- Use the existing authenticated API but keep the test instance isolated from production HA publication and devices.

## Enable the features on the test app

Updating retains the existing `/config/config.json`. Open **Configuration** in the EMHASS web interface for the test app, or edit that JSON file directly. Set these top-level keys and keep the existing battery sizing, efficiency, SoC and power limits.

```json
{
  "set_use_battery": true,
  "number_of_batteries": 2,
  "set_battery_fleet_exclusive_direction": true,
  "optimization_time_step": 15
}
```

If you edit the file directly, restart the test app so it reloads its configuration. You can also pass `"set_battery_fleet_exclusive_direction": true` on a single optimization request. An explicit JSON `false` restores independent directions for that request. Omitting the flag uses the configured value, which defaults to `false`.

For the heat pump, add `"minimum_on_timesteps": 4` to its existing `heat_topology.sources` entry, or include it in the `heat_topology` sent in the request. At 15-minute intervals four steps equal one hour. A continuously modulating heat pump also needs positive `min_power`, such as `440` W for a 1200 W source. The [heat topology guide](https://github.com/ErikT80/emhass/blob/v0.20.0-ems2/docs/heat_topology.md#minimum-on-duration) shows the full source, storage and flow setup.

On each MPC call, pass the measured `def_current_state` and the number of completed ON steps as `def_current_on_timesteps`, in the same order as the compiled loads. For a single flow that is ON and has completed two steps, use `[true]` and `[2]`. With an existing EV load followed by the heat pump, put the heat pump at index 1, for example `[false, true]` and `[0, 2]` if the EV is idle. Always derive these from measured state for a real replan.

## Verify with a dry run

Send the prepared MPC payload to the test app at `POST /api/v1/dry-run/naive-mpc-optim`. Include `prediction_horizon`, the PV, load and price forecasts, `outdoor_temperature_forecast`, `soc_init` and `soc_final` for both batteries, the topology if it is not set in the test config, and the current heat-pump state and elapsed steps. This route returns the proposed plan without publishing to Home Assistant or replacing the last plan.

```bash
curl -fsS -H "Authorization: Bearer $EMHASS_TEST_TOKEN" \
  -H 'Content-Type: application/json' --data-binary @mpc-test.json \
  "http://$HA_HOST:5001/api/v1/dry-run/naive-mpc-optim" > dry-run-result.json
jq -e '.dry_run and (.status == "ok") and (.plan | length > 0)' dry-run-result.json
jq -e 'all(.plan[]; ((.P_batt_0 > 0.01 and .P_batt_1 < -0.01) or
  (.P_batt_1 > 0.01 and .P_batt_0 < -0.01)) | not)' dry-run-result.json
jq '.plan[] | {timestamp, optim_status, P_deferrable0, P_batt_0, P_batt_1}' dry-run-result.json
```

`P_batt_0` and `P_batt_1` are positive on discharge and negative on charge. Check that every new ON run in `P_deferrable0` stays at or above the minimum power for four steps. For an already-running heat pump with two completed steps, check the first two steps. Use `P_deferrable1` if the EV precedes the heat pump. Battery exclusivity also applies to `Optimal (Relaxed)` results. For thermal verification, require `Optimal` and check the plan and warnings. A relaxed plan can omit the heat pump's minimum duration and minimum power.

To invoke the same test from Home Assistant, add a dedicated test command. Replace `HA_HOST` with the hostname or address of the instance hosting the test app.

```yaml
# Home Assistant configuration.yaml
rest_command:
  emhass_thermal_test_dry_run:
    url: http://HA_HOST:5001/api/v1/dry-run/naive-mpc-optim
    method: POST
    headers:
      authorization: !secret emhass_thermal_test_bearer
    content_type: application/json
    payload: "{{ runtime | to_json }}"
```

```yaml
# Home Assistant secrets.yaml
emhass_thermal_test_bearer: "Bearer REPLACE_WITH_TEST_TOKEN"
```

Call `rest_command.emhass_thermal_test_dry_run` with the MPC payload as its `runtime` data. For the current AppDaemon native writer, use an isolated replay payload. The separate EMS compatibility PR must qualify the candidate build before authorizing any dispatch. The existing active production settings are not changed by this PR.
