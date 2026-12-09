"""Discrete heat source validation, dispatch and thermal dynamics."""

from copy import deepcopy
from unittest.mock import patch

import cvxpy as cp
import numpy as np
import pandas as pd
import pytest

from emhass import command_line, last_run, plan_store, utils
from emhass.command_line import OptimizationCache
from tests.test_heat_topology_configured_loads import _optim_conf_from, _write
from tests.test_multi_battery_optimization import build_optimization

N = 10
ELGA = [0, 440, 1130]


def topology(levels=None, *, inertia=0.0, minimum_on=0):
    source = {
        "id": "elga",
        "type": "heatpump",
        "nominal_power": 1130,
        "min_power": 440,
        "treat_as_semi_cont": False,
        "supply_temperature": 30,
        "carnot_efficiency": 0.444,
        "max_thermal_power": 6800,
        "minimum_on_timesteps": minimum_on,
    }
    if levels is not None:
        source["allowed_power_levels"] = levels
    return {
        "sources": [source],
        "storage": [
            {
                "id": "living",
                "thermal_mass": 26.07,
                "loss_coefficient": 0.1543,
                "start_temperature": 20.2,
                "min_temperatures": [18] * N,
                "max_temperatures": [21] * N,
                "thermal_inertia": inertia,
            }
        ],
        "flows": [{"from": "elga", "to": "living"}],
    }


def optimizer(levels=None, *, grid_max=2000, config=None, **topology_args):
    conf = (
        utils.compile_heat_topology(topology(levels, **topology_args)) if config is None else config
    )
    return build_optimization(
        {
            "set_use_battery": False,
            "set_deferrable_load_single_constant": [False],
            "start_timesteps_of_each_deferrable_load": [0],
            "end_timesteps_of_each_deferrable_load": [0],
            **conf,
        },
        {"maximum_power_from_grid": grid_max},
    )


def solve(opt, *, outdoor=10.0, price=-0.2):
    index = pd.date_range("2026-01-03", periods=N, freq="30min", tz="UTC")
    frame = pd.DataFrame({"outdoor_temperature_forecast": outdoor}, index=index)
    return opt.perform_optimization(
        frame, np.zeros(N), np.zeros(N), np.broadcast_to(price, N), np.zeros(N), debug=True
    )


@pytest.mark.parametrize(
    ("levels", "grid", "expected"),
    [
        (ELGA, [0, 600, 1130], [0, 440, 1130]),
        ([1130, 0], [0, 600, 1130], [0, 0, 1130]),
        ([0, 440, 600, 810, 1130], [0, 500, 700, 930, 1200], [0, 440, 600, 810, 1130]),
    ],
)
def test_discrete_dispatch_and_legacy_modulation(levels, grid, expected):
    opt = optimizer(levels, grid_max=np.resize(grid, N).tolist())
    plan = solve(opt, outdoor=0)
    assert opt.optim_status == "Optimal"
    assert opt.prob.is_dcp(dpp=True)
    np.testing.assert_array_equal(plan.P_deferrable0, np.resize(expected, N))
    selectors = [v for v in opt.prob.variables() if v.name() == "levels_0"]
    assert sum(v.shape[0] for v in selectors) == len(levels) - 2

    legacy = optimizer(grid_max=np.resize(grid, N).tolist())
    baseline = solve(legacy, outdoor=0)
    np.testing.assert_allclose(baseline.P_deferrable0, np.minimum(np.resize(grid, N), 1130))
    assert not any(v.name() == "levels_0" for v in legacy.prob.variables())


@pytest.mark.parametrize(
    "levels",
    [
        [],
        [0],
        [440],
        [0, -1, 440],
        [0, 440, 440.0],
        [0, float("nan")],
        [0, float("inf")],
        [0, True],
        [0, "440"],
        [0, None],
        [0, 439],
        [0, 1131],
        "0,440",
    ],
)
def test_invalid_levels(levels):
    with pytest.raises(utils.RuntimeParamError, match="allowed_power_levels"):
        utils.compile_heat_topology(topology(levels))


def test_unsupported_configs():
    config = topology(ELGA)
    config["sources"][0]["allowed_power_levels"] = None
    with pytest.raises(utils.RuntimeParamError, match="finite numbers"):
        utils.compile_heat_topology(config)
    config = topology(ELGA)
    config["storage"].append({**config["storage"][0], "id": "other"})
    config["flows"].append({"from": "elga", "to": "other"})
    with pytest.raises(utils.RuntimeParamError, match="exactly one"):
        utils.compile_heat_topology(config)
    for field, value, error in (
        ("set_deferrable_load_single_constant", [True], "single-constant"),
        ("nominal_power_of_deferrable_loads", [[440, 1130]], "scalar nominal"),
        ("optimization_backend", "coordinator", "CVXPY"),
        ("cop_solver", "dp", "cop_solver=static"),
    ):
        opt = optimizer(ELGA)
        opt.optim_conf[field] = value
        with pytest.raises(utils.RuntimeParamError, match=error):
            solve(opt)
    config = topology(ELGA)
    config["sources"][0]["electric"] = False
    with pytest.raises(utils.RuntimeParamError, match="electric source"):
        utils.compile_heat_topology(config)


def test_persisted_topology_and_cache_key(tmp_path):
    configurations = [
        _optim_conf_from(_write(tmp_path, {"heat_topology": topology(levels)}))
        for levels in (None, ELGA, [0, 1130])
    ]
    assert configurations[1]["def_load_config"][0]["thermal_source"]["allowed_power_levels"] == ELGA
    keys = {
        OptimizationCache._compute_cache_key(
            conf, {}, "cost", {"optimization_time_step": pd.Timedelta(minutes=30)}
        )
        for conf in configurations
    }
    assert len(keys) == 3


def test_standalone_source_block_levels_and_ceiling_change_cache_key():
    def key(config):
        return OptimizationCache._compute_cache_key(
            config, {}, "cost", {"optimization_time_step": pd.Timedelta(minutes=30)}
        )

    conf = {
        "number_of_deferrable_loads": 1,
        "nominal_power_of_deferrable_loads": [1130],
        "def_load_config": [
            {
                "thermal_source": {"max_thermal_power": 6800},
                "thermal_battery": {"start_temperature": 20.2},
            }
        ],
    }
    enabled = deepcopy(conf)
    enabled["def_load_config"][0]["thermal_source"]["allowed_power_levels"] = ELGA
    two_levels = deepcopy(enabled)
    two_levels["def_load_config"][0]["thermal_source"]["allowed_power_levels"] = [0, 1130]
    capped = deepcopy(enabled)
    capped["def_load_config"][0]["thermal_source"]["max_thermal_power"] = 4000
    warmer = deepcopy(capped)
    warmer["def_load_config"][0]["thermal_battery"]["start_temperature"] = 20.7
    assert len({key(config) for config in (conf, enabled, two_levels, capped)}) == 4
    assert key(capped) == key(warmer)


def test_shared_tank_capped_heat_weather_lag_and_initial_state():
    config = topology(ELGA, inertia=1)
    config["storage"][0]["prior_heat"] = [0.2, 0.4]
    opt = optimizer(config=utils.compile_heat_topology(config))
    temps = np.array([4, 12] * 5)
    plan = solve(opt, outdoor=temps)
    assert opt.optim_status == "Optimal"
    np.testing.assert_array_equal(plan.P_deferrable0, 1130)
    predicted = opt.predicted_temps[0].value
    np.testing.assert_allclose(plan.predicted_temp_heater0, predicted, atol=0.005)
    cops = utils.resolve_thermal_battery_cop(config["sources"][0], temps)
    expected_heat = np.r_[[0.2, 0.4], np.minimum(6800, cops * 1130)[:7] / 2000]
    recovered_heat = np.diff(predicted) * 26.07 + 0.1543 * 0.5 * (predicted[:-1] - temps[:-1])
    np.testing.assert_allclose(recovered_heat, expected_heat, atol=1e-8)
    assert predicted[0] == pytest.approx(20.2)
    assert np.all((18 <= predicted) & (predicted <= 21))

    problem = opt.prob
    solve(opt, outdoor=temps, price=-0.4)
    assert opt.prob is problem
    solve(opt, outdoor=temps + 1)
    assert (
        opt.prob is not problem
    )  # Shared-tank forecast constants follow the existing rebuild rule.


def test_standalone_capped_heat_coefficients_refresh_on_cache_hit():
    conf = utils.compile_heat_topology(topology(ELGA))
    source = conf["def_load_config"][0]["thermal_source"]
    conf["def_load_config"] = [
        {
            "thermal_battery": {
                **source,
                "volume": 45,
                "start_temperature": 20.2,
                "min_temperatures": [18] * N,
                "max_temperatures": [23] * N,
                "draw_off_demand": [0.0] * N,
                "thermal_loss": 0,
                "thermal_inertia_time_constant": 1,
                "q_input_initial": 0.1,
            }
        }
    ]
    conf.pop("shared_thermal_tanks")
    opt = optimizer(config=conf)
    problem = None
    for outdoor in (0, 12):
        plan = solve(opt, outdoor=outdoor)
        assert opt.optim_status == "Optimal"
        np.testing.assert_array_equal(plan.P_deferrable0, 1130)
        if problem is not None:
            assert opt.prob is problem
        problem = opt.prob
        assert problem.is_dcp(dpp=True)
        cop = utils.resolve_thermal_battery_cop(source, [outdoor])[0]
        delivered_kwh = min(6800, cop * 1130) / 2000
        assert plan.q_input_heater0.iloc[0] == pytest.approx(0.1)
        assert plan.q_input_heater0.iloc[1] == pytest.approx((0.1 + delivered_kwh) / 2, abs=5e-5)


def test_desired_comfort_and_overshoot_use_discrete_heat():
    config = topology(ELGA)
    config["storage"][0].update(
        desired_temperatures=[20.4] * N, overshoot_temperature=20.45, penalty_factor=100
    )
    opt = optimizer(config=utils.compile_heat_topology(config))
    plan = solve(opt, outdoor=20.2, price=0.3)
    assert opt.optim_status == "Optimal"
    assert set(plan.P_deferrable0) <= set(ELGA)
    assert plan.P_deferrable0.sum() > 0
    assert plan.predicted_temp_heater0.max() >= 20.4
    assert opt.predicted_temps[0].value.max() <= 20.45 + 1e-7


def test_minimum_on_time_power_switches_and_rolling_obligation():
    opt = optimizer(ELGA, minimum_on=4)
    opt.optim_conf.update(
        def_current_state=[False],
        def_current_on_timesteps=[0],
        set_deferrable_max_startups=[1],
        set_deferrable_startup_penalty=[0.0001],
    )
    plan = solve(opt, price=[-1, 0.2, -1, 0.2, *([2] * 6)])
    assert opt.optim_status == "Optimal"
    np.testing.assert_array_equal(plan.P_deferrable0, [1130, 440, 1130, 440, *([0] * 6)])
    np.testing.assert_array_equal(plan.P_def_start_0, [1, *([0] * 9)])
    problem = opt.prob
    opt.optim_conf["def_current_state"] = [True]
    for elapsed in range(1, 5):
        opt.optim_conf["def_current_on_timesteps"] = [elapsed]
        plan = solve(opt, price=0.2)
        assert opt.prob is problem
        remaining = 4 - elapsed
        np.testing.assert_array_equal(plan.P_deferrable0, [440] * remaining + [0] * (N - remaining))
        np.testing.assert_array_equal(plan.P_def_start_0, 0)


def test_minimum_on_without_configured_electrical_minimum():
    config = topology(ELGA, minimum_on=4)
    config["sources"][0]["min_power"] = 0
    opt = optimizer(config=utils.compile_heat_topology(config))
    plan = solve(opt, price=[-1, *([0.1] * 9)])
    np.testing.assert_array_equal(plan.P_deferrable0, [1130, 440, 440, 440, *([0] * 6)])


def test_enabling_disabling_levels_rebuilds_an_existing_optimizer():
    opt = optimizer(grid_max=650)
    source = opt.optim_conf["def_load_config"][0]["thermal_source"]
    for levels, expected in ((None, 650), (ELGA, 440), ([0, 1130], 0), (None, 650)):
        previous = opt.prob
        if levels is None:
            source.pop("allowed_power_levels", None)
        else:
            source["allowed_power_levels"] = levels
        plan = solve(opt, outdoor=0)
        assert opt.prob is not previous
        np.testing.assert_allclose(plan.P_deferrable0, expected, atol=1e-8)


def test_structured_plan_preserves_fractional_setpoints():
    power = 440.12345678901234
    plan = solve(optimizer([0, power]), outdoor=0)
    np.testing.assert_array_equal(plan.P_deferrable0, power)
    assert {row["P_deferrable0"] for row in plan_store.serialize(plan)} == {power}


def test_relaxed_retry_can_relax_other_loads_but_keeps_levels_and_minimum_on(tmp_path):
    conf = utils.compile_heat_topology(topology(ELGA, minimum_on=4))
    conf.update(
        number_of_deferrable_loads=2,
        nominal_power_of_deferrable_loads=[1130, 1000],
        minimum_power_of_deferrable_loads=[440, 0],
        treat_deferrable_load_as_semi_cont=[False, True],
        set_deferrable_load_single_constant=[False, False],
        start_timesteps_of_each_deferrable_load=[0, 0],
        end_timesteps_of_each_deferrable_load=[0, 0],
        operating_hours_of_each_deferrable_load=[0, 1],
        is_electric_load=[True, True],
        set_deferrable_startup_penalty=[0.0001, 0],
        set_deferrable_max_startups=[0, 0],
        deferrable_load_max_cost=[0, 0],
        cost_forecast_per_deferrable_load=[None, None],
        def_current_state=[True, False],
        def_current_on_timesteps=[2, 0],
    )
    opt = optimizer(config=conf, grid_max=750)
    plan = solve(opt, price=0.2)
    assert opt.optim_status == "Optimal (Relaxed)"
    np.testing.assert_array_equal(plan.P_deferrable0, [440, 440, *([0] * 8)])
    np.testing.assert_array_equal(plan.P_def_start_0, 0)
    assert plan.P_deferrable1.sum() == pytest.approx(2000)
    assert any((plan.P_deferrable1 > 0) & (plan.P_deferrable1 < 1000))
    assert opt.optim_conf["treat_deferrable_load_as_semi_cont"] == [False, True]

    # The same on-time obligation becomes infeasible below the lowest ON level.
    blocked = optimizer(ELGA, minimum_on=4, grid_max=400)
    blocked.optim_conf.update(def_current_state=[True], def_current_on_timesteps=[2])
    failed = solve(blocked)
    assert blocked.optim_status == "Infeasible"
    assert list(failed) == ["optim_status"]

    input_data = {"emhass_conf": {"data_path": tmp_path}, "stage_times": {}}
    valid = optimizer(ELGA, minimum_on=4)
    valid_plan = solve(valid)
    stamp = command_line._record_optim_snapshot(
        input_data, last_run.ACTION_NAIVE_MPC_OPTIM, valid_plan, 0, valid.logger
    )
    assert stamp is not None
    command_line._record_optim_snapshot(
        input_data, last_run.ACTION_NAIVE_MPC_OPTIM, failed, 0, blocked.logger
    )
    assert last_run.read(tmp_path)["status"] == "infeasible"
    assert plan_store.stamp(plan_store.read(tmp_path)) == stamp


def test_dispatch_rounds_only_solver_noise_and_rejects_an_intermediate_solution():
    original = cp.Problem.solve
    opt = optimizer(ELGA)

    def simulate_solver_noise(problem, *args, **kwargs):
        result = original(problem, *args, **kwargs)
        variable = opt.vars["p_deferrable"][0]
        variable.value = variable.value + drift
        return result

    with patch.object(cp.Problem, "solve", simulate_solver_noise):
        drift = 0.0001
        plan = solve(opt, outdoor=0)
        np.testing.assert_array_equal(plan.P_deferrable0, 1130)
        drift = 5
        plan = solve(opt, outdoor=0)
        assert list(plan) == ["optim_status"]
        assert opt.optim_status == "Invalid Discrete Dispatch"
