# Discrete thermal power validation

## Production baseline

The feature branch is based on `validation/emhass-v0.20.0-ems1` at
`969d69dc794a4c941516d91ba6098560d3e31fb4`, the target of the annotated
`v0.20.0-ems1` tag. The publication workflow ran from
`publication/v0.20.0-ems1` at `6c52459c4bf432587ba513702a9852a6300cb8ac`
and explicitly checked out the qualified source commit. The resulting image
index digest was
`sha256:6507b41f4ad5722bc338d2138c69f1cd1f643540778d550ef82446f973142b0f`.
[Fork release tag](https://github.com/ErikT80/emhass/tree/v0.20.0-ems1) ·
[Publication run](https://github.com/ErikT80/emhass/actions/runs/48064259988)

The fork's default `master` was `2ee2c6fd`. The tag includes the fork's
battery fleet exclusive-direction and topology minimum-on-time features.
The upstream `master` checkout at `925865a1` had no equivalent thermal
discrete-power option.

## Changed files

- `src/emhass/utils.py` validates discrete source settings and preserves them
  through topology compilation and runtime overrides.
- `src/emhass/optimization.py` selects ordered electrical levels, supplies the
  corresponding capped heat to both thermal models, and retains the selectors
  during fallback. `src/emhass/command_line.py` accounts for a separate source
  block in the standalone thermal battery's cache key.
  `src/emhass/plan_store.py` preserves setpoint precision in the structured response.
- `scripts/generate_openapi.py` and `src/emhass/static/openapi.json` describe the
  optional nested configuration. `docs/heat_topology.md` and
  `docs/passing_data.md` document the source and request formats.
- `tests/test_thermal_discrete_power.py` and `tests/test_thermal_test_release.py`
  exercise discrete dispatch and the existing EMS features.
  `scripts/replay_ems_mpc.py` adds discrete setpoints and a thermal-ceiling
  exercise to the existing replay harness.

## Local checks

The targeted runtime and configuration run passed 383 tests, including the
authenticated MPC endpoint, exact plan serialization, discrete fallback,
both thermal models and the separate-source cache key. The coordinator and
participant runs also passed. Repository-wide Ruff lint and formatting and
the OpenAPI generation check passed.

The unmodified production baseline ran all 13,255 test items on Linux
with CPython 3.12.14. It reported 13,116 passed, 47 skipped, 90 expected
failures, two failed tests and two failed proxy subtests. The overshoot
test expected `Optimal` and received a feasible incumbent. It passed in
the targeted rerun on both checkouts. The CA-bundle test observed two
certificates where it expected one and failed on both checkouts in the
targeted rerun. Both proxy subtests passed on both checkouts when the
local rerun removed the injected lowercase proxy variables so the tests'
own loopback proxy could take effect.

The candidate ran all 13,285 test items under the same test environment.
It reported 13,147 passed, 47 skipped, 90 expected failures, one failed test
and two failed subtests. The failures were the same CA-bundle and proxy
cases seen on the baseline. The candidate passed the overshoot test in the
full run and introduced no new test failures.

## 72-hour synthetic MPC replay

The existing authenticated dry-run harness uses 288 15-minute steps, the two
production-size batteries with fleet exclusive direction, the EV, and three
sequence loads. The checked-in AppDaemon model specifies 440–1130 W
electrical, 6800 W thermal, Carnot efficiency 0.444, 30 °C
effective supply, four ON steps, 26.07 kWh/K thermal mass, 0.1543 kW/K loss
coefficient, and a 0.5-hour heat delay. Weather, PV, demand, tariff, initial
state and comfort trajectories come from the deterministic replay fixture.
The milder weather case increases the outdoor forecast by 3 °C to exercise
the thermal ceiling.

A complete historical 72-hour input with thermal and battery state was
unavailable. The replay below is synthetic.

- A uses the existing continuous 440–1130 W ON range.
- B uses `[0, 440, 1130]` W.
- C uses `[0, 1130]` W.

Run from EMHASS with the test dependencies installed.

```bash
python scripts/replay_ems_mpc.py --solver-timeout 60 --case normal-288 --case thermal-ceiling-288
python scripts/replay_ems_mpc.py --solver-timeout 60 --case normal-288 --case thermal-ceiling-288 --allowed-power-levels 0 440 1130
python scripts/replay_ems_mpc.py --solver-timeout 60 --case normal-288 --case thermal-ceiling-288 --allowed-power-levels 0 1130
```

HiGHS 1.15.1 ran through CVXPY 1.9.3 with one solver thread and a 1% relative
gap target. Solver wall time and exact objective below were collected
from CVXPY solver statistics and the accepted value of the maximized profit objective. Grid energy,
comfort, and dispatch were read from the structured response. Thermal energy
is generated heat before the existing half-hour delivery delay, calculated
from the chosen electrical power and capped weather COP.

| Forecast | Case | Status | HiGHS time (s) | Objective | Elga electric (kWh) | Elga heat (kWh) | Indoor range (°C) | Largest comfort violation (°C) |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| Normal | A | Optimal | 8.03 | 2.348981 | 21.290 | 123.218 | 19.30–21.00 | 0 |
| Normal | B | Optimal | 20.87 | 2.336535 | 21.350 | 123.486 | 19.31–21.00 | 0 |
| Normal | C | Optimal (Incumbent) | 60.01 | 2.232773 | 21.470 | 124.356 | 19.30–20.99 | 0 |
| Milder | A | Optimal | 6.19 | 3.064738 | 14.024 | 92.170 | 19.30–21.00 | 0 |
| Milder | B | Optimal | 18.67 | 3.114743 | 15.085 | 92.346 | 19.30–21.00 | 0 |
| Milder | C | Optimal (Incumbent) | 60.02 | 3.018033 | 15.255 | 91.800 | 19.32–20.95 | 0 |

| Forecast | Case | New starts | Elga ON (h) | Power transitions (while ON) | Battery 0 / 1 charge (kWh) | Battery 0 / 1 discharge (kWh) | Grid import / export (kWh) | Steps at 6800 W |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | ---: |
| Normal | A | 11 | 23.75 | 43 (20) | 24.85 / 24.57 | 19.88 / 19.65 | 91.28 / 5.79 | 0 |
| Normal | B | 11 | 25.00 | 30 (7) | 24.91 / 24.01 | 19.93 / 19.21 | 91.23 / 5.77 | 0 |
| Normal | C | 9 | 19.00 | 19 (0) | 25.25 / 23.48 | 20.20 / 18.78 | 91.68 / 6.14 | 0 |
| Milder | A | 5 | 15.50 | 32 (21) | 24.46 / 24.10 | 19.56 / 19.28 | 84.87 / 6.81 | 44 |
| Milder | B | 5 | 16.25 | 16 (5) | 24.59 / 23.77 | 19.67 / 19.02 | 85.68 / 6.59 | 46 |
| Milder | C | 5 | 13.50 | 11 (0) | 24.55 / 23.37 | 19.64 / 18.70 | 85.96 / 6.79 | 54 |

Power transitions count every change above 0.01 W. The parenthesized count
covers changes between nonzero values. New starts exclude the compressor
run already in progress at the start of the replay. Every new start had
four consecutive ON intervals. All six runs had zero opposite-direction
battery intervals. Appliance sequence profiles matched within 0.000001 W.
In the milder case A reached the thermal ceiling in 44 intervals by
modulating electrical power. B and C retained the 1130 W setpoint while
modeled heat saturated, on 46 and 54 steps respectively. The normal
B and C plans used precisely their configured setpoints.

C reached the time limit with feasible incumbents and gaps of 4.43% and 2.47%.
The planned costs are solver results at their respective gaps. The COP model
has no compressor-level efficiency term and cannot estimate energy savings
from avoiding intermediate compressor speeds.

With the setting omitted, three alternating repetitions per checkout produced
identical Elga schedules and objective values on the normal fixture. Median
HiGHS time was 8.66 s on the release source and 8.40 s on the candidate
(candidate range 8.28–11.93 s). Median request time was 9.71 s and 9.46 s
respectively. This small, shared-host comparison found no material median
slowdown when the feature was disabled.

A separate B dry-run with a 10 W grid limit returned `Infeasible` after the
retry. The response contained status rows without dispatch columns.
A regression test also verifies that a failed run leaves the previous
successful structured plan available.

With the replay harness's default 20-second limit, B returned `Optimal`
on the normal input and `Optimal (Incumbent)` on its next 15-minute MPC call.
The rolling plan kept the remaining ON interval and met the four-step minimum
on all new starts. HiGHS reported a 2.46% gap on that incumbent.
