"""Replay synthetic EMS payloads through a checkout's real dry-run handler.

From either EMHASS worktree, use its test environment and run the same copy of
this script. Only Home Assistant is replaced by the checkout's test fixture.
The script writes JSON lines to stdout and logs to stderr.
"""

import argparse
import asyncio
import json
import logging
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import time_machine
import yaml

sys.path.insert(0, str(Path.cwd()))

TOKEN = "fixture-token-for-local-ems-replay-only"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
DAY = "2026-11-17T06:00:00+00:00"


def ems_config(repo, revision, path):
    return yaml.safe_load(
        subprocess.check_output(["git", "-C", str(repo), "show", f"{revision}:{path}"])
    )


def payload(n, thermal_cap, electrical_cap, production_model=None):
    source = {
        "id": "elga",
        "type": "heatpump",
        "nominal_power": electrical_cap,
        "min_power": 440,
        "treat_as_semi_cont": False,
        "supply_temperature": 30,
        "carnot_efficiency": 0.444,
        "max_thermal_power": thermal_cap,
        "minimum_on_timesteps": 4,
    }
    storage = {
        "id": "living",
        "thermal_mass": 26.07,
        "loss_coefficient": 0.1543,
        "thermal_inertia": 0.5,
    }
    flow = {"from": "elga", "to": "living"}
    if production_model:
        source = production_model["source"]
        storage = production_model["storage"]
        flow = production_model["flow"]
    storage = {
        **storage,
        "start_temperature": 20.2,
        "min_temperatures": [19.3] * n,
        "max_temperatures": [21.0] * n,
    }
    return {
        "optimization_time_step": 15,
        "prediction_horizon": n,
        "set_use_pv": True,
        "set_use_battery": True,
        "number_of_batteries": 2,
        "inverter_is_hybrid": False,
        "battery_nominal_energy_capacity": [8000, 8000],
        "battery_charge_power_max": [2400, 2400],
        "battery_discharge_power_max": [2400 / 0.8944] * 2,
        "battery_charge_efficiency": [0.8944] * 2,
        "battery_discharge_efficiency": [0.8944] * 2,
        "battery_minimum_state_of_charge": [0.05, 0.05],
        "battery_maximum_state_of_charge": [1.0, 1.0],
        "soc_init": [0.35, 0.72],
        "soc_final": [0.35, 0.72],
        "set_battery_fleet_exclusive_direction": True,
        "heat_topology": {
            "extend_deferrable_loads": True,
            "sources": [source],
            "storage": [storage],
            "flows": [flow],
        },
        "number_of_deferrable_loads": 4,
        "nominal_power_of_deferrable_loads": [
            3680,
            [300, 1800, 0, 200, 500],
            [400, 1800, 0, 950],
            [1050, 950, 0, 700],
        ],
        "minimum_power_of_deferrable_loads": [1380, 0, 0, 0],
        "operating_timesteps_of_each_deferrable_load": [8, 5, 4, 4],
        "start_timesteps_of_each_deferrable_load": [0, 0, 7, 0],
        "end_timesteps_of_each_deferrable_load": [34, 45, 50, 56],
        "def_current_state": [False, False, False, False, True],
        "def_current_on_timesteps": [0, 0, 0, 0, 2],
        "outdoor_temperature_forecast": [6.0 + 0.5 * ((i // 12) % 4) for i in range(n)],
        "pv_power_forecast": [
            max(0, (3400 if i < 96 else 1400) - 155 * abs(i % 96 - 29)) for i in range(n)
        ],
        "load_power_forecast": [700 + 90 * (i % 7) for i in range(n)],
        "load_cost_forecast": [
            -0.07 if 11 <= i % 96 <= 24 else 0.39 if 48 <= i % 96 <= 75 else 0.17 for i in range(n)
        ],
        "prod_price_forecast": [0.04] * n,
        "def_current_operating_timesteps": [0] * 5,
        "lp_solver_timeout": 20,
        "lp_solver_mip_rel_gap": 0.01,
        "num_threads": 1,
    }


def scenarios(thermal_cap, electrical_cap, production_model):
    base = payload(288, thermal_cap, electrical_cap, production_model)
    yield "normal-288", DAY, base
    mild = deepcopy(base)
    mild["outdoor_temperature_forecast"] = [
        temperature + 3 for temperature in mild["outdoor_temperature_forecast"]
    ]
    yield "thermal-ceiling-288", DAY, mild
    yield "extended-480", DAY, payload(480, thermal_cap, electrical_cap, production_model)
    for name, changes in (
        ("nearly-empty", {"soc_init": [0.055, 0.075], "soc_final": [0.055, 0.075]}),
        ("nearly-full", {"soc_init": [0.975, 0.995], "soc_final": [0.975, 0.995]}),
        ("blocked", {"battery_availability": [[1] * 48 + [0] * 16 + [1] * 224, 1]}),
        (
            "directional",
            {"battery_discharge_availability": [[1] * 48 + [0] * 24 + [1] * 216, 1]},
        ),
        (
            "sequence-in-progress",
            {
                "def_current_state": [False, True, False, False, True],
                "def_current_on_timesteps": [0, 2, 0, 0, 2],
                "def_current_operating_timesteps": [0, 2, 0, 0, 0],
            },
        ),
        ("thermal-off", {"def_current_state": [False] * 5, "def_current_on_timesteps": [0] * 5}),
        (
            "infeasible",
            {
                "maximum_power_from_grid": 10,
                "pv_power_forecast": [0] * 288,
                "battery_availability": [0, 0],
            },
        ),
    ):
        yield name, DAY, {**deepcopy(base), **changes}
    near_end = payload(60, thermal_cap, electrical_cap, production_model)
    near_end["def_current_state"] = [False] * 5
    near_end["def_current_on_timesteps"] = [0] * 5
    near_end["def_availability"] = [1, 1, 1, 1, [0] * 58 + [1, 1]]
    near_end["heat_topology"]["storage"][0]["min_temperatures"] = [16.0] * near_end[
        "prediction_horizon"
    ]
    near_end["load_cost_forecast"][-2:] = [-0.5, -0.5]
    yield "thermal-horizon-end", DAY, near_end
    # Production pre-2027 saldering, positive wholesale of €0.10/kWh.
    # Daylight export includes the 10% bonus on wholesale + €0.02 fee.
    premium = payload(60, thermal_cap, electrical_cap, production_model)
    premium["load_cost_forecast"] = [0.25185] * 60
    premium["prod_price_forecast"] = [0.25185] * 12 + [0.26385] * 32 + [0.25185] * 16
    yield "saldering-daylight-premium", DAY, premium
    next_tick = deepcopy(base)
    next_tick["def_current_on_timesteps"][-1] = 3
    next_tick["soc_init"] = [0.36, 0.71]
    yield "rolling-15m", "2026-11-17T06:15:00+00:00", next_tick
    yield "dst-fall-back", "2026-10-24T22:30:00+00:00", deepcopy(base)
    yield "dst-spring-forward", "2026-03-28T22:30:00+00:00", deepcopy(base)


def measure(answer, duration, code, name, body):
    from emhass.utils import resolve_thermal_battery_cop

    plan = answer.get("plan") or []
    row = {
        "case": name,
        "http": code,
        "status": answer.get("status"),
        "schema": answer.get("schema_version"),
        "version": answer.get("emhass_version"),
        "request_s": round(duration, 3),
        "steps": len(plan),
        "errors": answer.get("errors", []),
    }
    if not plan:
        return row
    row["solver_status"] = plan[0].get("optim_status")
    if row["solver_status"] not in {"Optimal", "Optimal (Incumbent)", "Optimal (Relaxed)"}:
        return row

    def series(key):
        return [r.get(key) for r in plan]

    def energy(values):
        return sum(values) / 4000

    def starts(values):
        return [
            i for i, val in enumerate(values) if val > 0.01 and (i == 0 or values[i - 1] <= 0.01)
        ]

    grid = series("P_grid")
    imported, exported = series("P_grid_pos"), series("P_grid_neg")
    row["simultaneous_grid_intervals"] = sum(
        imp > 0.01 and exp < -0.01 for imp, exp in zip(imported, exported, strict=True)
    )
    row["grid_balance_error_w"] = max(
        abs(net - imp - exp) for net, imp, exp in zip(grid, imported, exported, strict=True)
    )
    row["grid_import_intervals"] = sum(imp > 0.01 for imp in imported)
    row["grid_export_intervals"] = sum(exp < -0.01 for exp in exported)
    row["export_premium_intervals"] = sum(
        exp > imp
        for imp, exp in zip(body["load_cost_forecast"], body["prod_price_forecast"], strict=True)
    )
    row["heat_peak_w"] = max(series("P_deferrable4"))
    b0, b1 = series("P_batt_0"), series("P_batt_1")
    heat = series("P_deferrable4")
    on = [power > 0.01 for power in heat]
    source = body["heat_topology"]["sources"][0]
    cops = resolve_thermal_battery_cop(source, body["outdoor_temperature_forecast"])
    uncapped_heat = [float(power * cop) for power, cop in zip(heat, cops, strict=True)]
    cap = source.get("max_thermal_power", float("inf"))
    delivered = [min(thermal_power, cap) for thermal_power in uncapped_heat]
    temp = series("predicted_temp_heater4")
    row.update(
        solver_times=answer.get("stage_times", (answer.get("summary") or {}).get("stage_times")),
        columns=list(plan[0]),
        first_timestamp=plan[0].get("timestamp"),
        last_timestamp=plan[-1].get("timestamp"),
        cost=round(sum(series("cost_profit")), 6),
        import_kwh=round(energy([max(val, 0) for val in grid]), 6),
        export_kwh=round(energy([-min(val, 0) for val in grid]), 6),
        cross_flow=sum(a * b < -0.0001 for a, b in zip(b0, b1, strict=True)),
        max_discharge_w=[max(b0), max(b1)],
        battery_soc_range=[
            [min(series(f"SOC_opt_{i}")), max(series(f"SOC_opt_{i}"))] for i in range(2)
        ],
        heat_starts=starts(heat),
        heat_new_startups=len(starts(heat)) - int(on[0] and body["def_current_state"][4]),
        heat_on=sum(on),
        heat_min_w=min((v for v in heat if v > 0.01), default=0),
        heat_electrical_kwh=energy(heat),
        heat_delivered_kwh=energy(delivered),
        heat_at_thermal_ceiling_steps=sum(abs(power - cap) <= 0.01 for power in delivered),
        heat_capped_steps=sum(power > cap + 0.01 for power in uncapped_heat),
        heat_power_transitions=sum(abs(a - b) > 0.01 for a, b in zip(heat, heat[1:])),
        indoor_c=[min(temp), max(temp)],
        battery_charge_kwh=[energy([-min(w, 0) for w in battery]) for battery in (b0, b1)],
        battery_discharge_kwh=[energy([max(w, 0) for w in battery]) for battery in (b0, b1)],
        heat_short_starts=[
            i for i in starts(heat) if i > 0 and (i + 4 > len(heat) or not all(on[i : i + 4]))
        ],
        ev_starts=starts(series("P_deferrable0")),
        sequences={},
    )
    for index in range(1, 4):
        values = series(f"P_deferrable{index}")
        elapsed = body["def_current_operating_timesteps"][index]
        profile = body["nominal_power_of_deferrable_loads"][index][elapsed:]
        first_power = next((i for i, value in enumerate(profile) if value > 0.01), None)
        first_on = next(iter(starts(values)), None)
        start = None if first_on is None or first_power is None else first_on - first_power
        # A zero within a profile is part of the same sequence, not a second start.
        expected = [0.0] * len(plan)
        if start is not None and 0 <= start <= len(plan) - len(profile):
            expected[start : start + len(profile)] = profile
        row["sequences"][index] = {
            "start": start,
            "elapsed_before_horizon": elapsed,
            "end": None if start is None else start + len(profile),
            "deadline": min(body["end_timesteps_of_each_deferrable_load"][index], len(plan)),
            "max_profile_error_w": max(
                abs(observed - target) for observed, target in zip(values, expected, strict=True)
            ),
        }
    row["timestamps"] = series("timestamp")
    excursions = []
    for temp, lower, upper in zip(
        series("predicted_temp_heater4"),
        series("min_temp_heater4"),
        series("max_temp_heater4"),
        strict=True,
    ):
        if temp is None:
            continue
        if lower is not None:
            excursions.append(lower - temp)
        if upper is not None:
            excursions.append(temp - upper)
    row["comfort_bound_checks"] = len(excursions)
    row["comfort_max_violation_c"] = max(0, *excursions) if excursions else None
    for key in (
        "P_batt_0",
        "P_batt_1",
        "SOC_opt_0",
        "SOC_opt_1",
        *(f"P_deferrable{i}" for i in range(5)),
    ):
        row[key] = series(key)
    for key in plan[0]:
        if any(part in key for part in ("temp_", "heating_demand", "thermal", "q_input")):
            row[key] = series(key)
    return row


def main():
    from tests.test_dry_run import _data_copy, _from_file, _web, _write_params

    from emhass import api_auth, web_server

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", help="Run the named case only (repeatable)")
    parser.add_argument("--thermal-cap", type=int, default=6800)
    parser.add_argument("--electrical-cap", type=int, default=1130)
    parser.add_argument("--ems-repo", type=Path)
    parser.add_argument("--ems-ref", default="origin/main")
    parser.add_argument("--solver-timeout", type=int, default=20)
    parser.add_argument("--allowed-power-levels", nargs="+", type=float)
    parser.add_argument("--disable-extensions", action="store_true")
    args = parser.parse_args()
    production_model = None
    if args.ems_repo:
        thermal = ems_config(
            args.ems_repo, args.ems_ref, ".homeassistant/scripts/ems_thermal_configuration.yaml"
        )["sequence"][0]["variables"]["thermal_config"]
        production_model = thermal["model"]

    def configure(params):
        params["retrieve_hass_conf"]["optimization_time_step"] = 15
        params["retrieve_hass_conf"]["time_zone"] = "Europe/Amsterdam"
        params["retrieve_hass_conf"]["continual_publish"] = False

    async def request(client, body):
        start = perf_counter()
        response = await client.post("/api/v1/dry-run/naive-mpc-optim", json=body, headers=HEADERS)
        return await response.get_json(), perf_counter() - start, response.status_code

    logging.basicConfig(stream=sys.stderr)
    with _data_copy() as data:
        _write_params(data, configure)
        options = data / "options.json"
        options.write_text(json.dumps({"emhass_api_token": TOKEN}))
        api_auth.reset()
        try:
            asyncio.run(api_auth.configure(None, options, web_server.app.logger, data_dir=data))
            for name, now, body in scenarios(
                args.thermal_cap, args.electrical_cap, production_model
            ):
                if args.case and name not in args.case:
                    continue
                body["lp_solver_timeout"] = args.solver_timeout
                if args.allowed_power_levels is not None:
                    body["heat_topology"]["sources"][0]["allowed_power_levels"] = (
                        args.allowed_power_levels
                    )
                if args.disable_extensions:
                    body["set_battery_fleet_exclusive_direction"] = False
                    for source in body["heat_topology"]["sources"]:
                        source.pop("minimum_on_timesteps", None)

                try:
                    with _web(data) as client, _from_file(), time_machine.travel(now, tick=False):
                        row = measure(*asyncio.run(request(client, body)), name, body)
                except (KeyError, TypeError, ValueError) as error:
                    row = {"case": name, "measurement_error": str(error)}
                print(json.dumps(row, allow_nan=False), flush=True)
        finally:
            api_auth.reset()


if __name__ == "__main__":
    main()
