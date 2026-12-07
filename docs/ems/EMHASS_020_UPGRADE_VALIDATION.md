# Validatie EMHASS 0.20.0 voor de EMS-fork

## Status

Releasecandidate voor review in [PR #1](https://github.com/ErikT80/emhass/pull/1). De kwalificatie voor publicatie blijft open vanwege de suite-uitkomst, de lokale Docker-blokkades en de aparte EMS-versiepoort. Upstream is tag `v0.20.0`, commit `02717ec4685ab1c30067c44b8ee7de73dc6c7e75`. De productiebaseline is tag `v0.18.10-ems1`, commit `f0df3b9ea9d178b1ccd727fc0d055a1bbc89a781`. De kandidaat meldt `0.20.0+ems1` in Python en in de bestaande API-versievelden. De beoogde add-on- en imagetag is `v0.20.0-ems1`. De lokaal gebouwde wheel bevat `Version: 0.20.0+ems1`.

## Git-inventaris en branchstrategie

Bij aanvang meldde `git ls-remote --heads --tags origin` acht branches en één geannoteerde forktag. Lokaal stond `work` op dezelfde commit als `origin/master`. GitHub had één open PR en geen gesloten PR's. De officiële tags `v0.18.9`, `v0.18.10`, `v0.19.0` en `v0.20.0` komen uit de upstreamgeschiedenis. De forkbranches van 0.18.x hebben tegen de officiële tags dezelfde Git-merge-base `7ce8f667`. De branchintegraties op de fork zijn te herkennen aan hun eigen releasecommits en merge-ouders. Verschillen in de Git-grafiek alleen overschatten hier de hoeveelheid eigen code.

| Oorspronkelijke branch | Head bij aanvang | Inhoud en status | Opvolger en controles |
| --- | --- | --- | --- |
| `master` | `c0377eaa` | 0.18.10. De tree verschilt van de officiële 0.18.10-tag met twee binaire testfixtures. | [PR #4](https://github.com/ErikT80/emhass/pull/4) bevat `ddfe195e`, met het vorige `master` als eerste ouder en de exacte upstream-tree. |
| `feature/battery-fleet-exclusive-direction` | `9c1eb415` | Eén batterijcommit boven fork-`master`. | `feature/battery-fleet-exclusive-direction-v0.20.0` op `fd1b2bcf`. [PR #3](https://github.com/ErikT80/emhass/pull/3) bevat configuratie-, batterij- en omvormertests. |
| `feature/heat-topology-minimum-on-time` | `310af133` | Zes thermische commits en de merge naar fork-0.18.9, met cachefix. | `feature/heat-topology-minimum-on-time-v0.20.0` op `1851024a`. Gerichte thermische, runtime- en cachetests. |
| `feature/heat-topology-minimum-on-time-upstream` | `33ce84e3` | Dezelfde zes thermische veranderingen als een afzonderlijke patchserie op de 0.18.10-forkbasis. | `feature/heat-topology-minimum-on-time-upstream-v0.20.0` wijst eveneens naar `1851024a`. De gedeelde port heeft geen EMS- of add-onbestanden. [PR #2](https://github.com/ErikT80/emhass/pull/2) |
| `release/thermal-min-on-v0.18.9` | `f0df3b9e` | De historische branchnaam eindigt op 0.18.9. De head is de 0.18.10-ems1-productierelease. | Behouden als rollbackbasis. |
| `validation/emhass-v0.18.10-ems1` | `667856ae` | Productie plus historische validatieworkflow. | Behouden als historische validatiebranch. |
| `validation/emhass-v0.20.0-base` | `02717ec4` | Exact de officiële upstream-release. | Schone test- en vergelijkingsbasis voor de kandidaat en beide features. |
| `validation/emhass-v0.20.0-ems1` | `8f3697d0` | Zeven commits met de bestaande kandidaatport, add-on en testworkflows. | Fast-forward bijgewerkt in [PR #1](https://github.com/ErikT80/emhass/pull/1). |

`origin/master..f0df3b9e` bevat twaalf commits en 25 gewijzigde bestanden. De commits omvatten de zes thermische patches, de batterijpatch, de twee add-onbuildcommits en drie integratiemerges. De twee thermische portbranches hebben dezelfde feature-inhoud op de nieuwe basis. `git range-diff` koppelt vijf van de zes oude patches exact. De zesde telt in de versie op 0.18.10 via de upstream-binary voor een volledige ON-stap, terwijl de oudere versie de bestaande ON-binary gebruikte. De port behoudt de 0.20.0-regel dat een eventuele fractiestap niet als volledige stap telt voor minimum-on. De reeks bestaat uit `0f93d9ff`, `aed8c0a6`, `55da362a`, `ccb9efe6`, `2caad4d1`, `9efabe7f`, `310af133`, `4163effb`, `1dbc1bff`, `9c1eb415`, `8220e430` en `f0df3b9e`. De oorspronkelijke thermische serie begon boven upstream-commit `26385683`, de upstreamgerichte serie en batterijpatch direct boven fork-0.18.10 `c0377eaa`. De merge naar fork-0.18.9 haalde `08047a9c` binnen. De oorspronkelijke branches, historische fixtures en productietag blijven bereikbaar. De forkconfiguratie voor de upstream-workflow `publish_docker-test.yaml` is vóór de merge uitgeschakeld. Die workflow kon bij een push naar `master` automatisch naar GHCR publiceren. GitHub bevestigde `disabled_manually`. [PR #4](https://github.com/ErikT80/emhass/pull/4) is vervolgens regulier gemerged. `origin/master` staat op `2ee2c6fd`, met een identieke tree aan `v0.20.0` en behoud van het oude `master` als voorouder.

De officiële vergelijking 0.18.10–0.20.0 telt 344 commits en 172 gewijzigde bestanden. De tussenliggende diffs tellen 97 bestanden voor 0.19.0 en 121 voor 0.20.0. Voor de beoordeling zijn de forkpatches vergeleken met de uitgebrachte upstream-tree en de eerdere productietree. Alleen de specifieke optimizer-, compiler-, cache-, configuratie- en metadatawijzigingen zijn overgenomen. De oude offline-startaanpassing aan Dockerfile is vervallen. Upstream start rechtstreeks vanuit de tijdens de build geïnstalleerde virtualenv.

## Veiligheid en functies

- De fleetfunctie blijft standaard uit en is per aanvraag instelbaar. Voor CVXPY deelt de vloot één richting wanneer omvormerconstraints dit toelaten. Bij hybride PV-spill behouden individuele batterijen hun stand-by-binary. De fleetlimiet rekent in dezelfde eenheid als de laadvariabelen, dus met de laadefficiënties. Beschikbaarheid, directionele ontlaadbeschikbaarheid, SOC-ondergrens en bestaande groepen blijven aanvullende constraints. De fleetconstraint blijft in de relaxed retry actief. De coordinator wordt geweigerd als de actieve functie voor meerdere batterijen nodig is.
- Warmtebronnen krijgen per flow een native minimumduur, met de upstream per-parametergrens en de bestaande totale minimumtijdbegroting. Dezelfde compilatie voedt de save- en runtime-begrotingen. In append-modus beginnen de flowindices na de gewone lasten. Topologieën zonder positieve bronduur behouden in replacement-modus hun native minimumtijden. Bij positieve duur worden late starts geweigerd en wordt gemeten elapsed time via de native carryover verwerkt. Ontbrekende status en elapsed time leveren waarschuwingen op. Met een relaxed resultaat kan de EMS geen gevalideerde minimale draaitijd afleiden. De coordinator accepteert deze thermische constraint niet.
- De minimumvermogensgrens blijft onderdeel van de structurele cache-key. De vlootoptie en gecompileerde warmteparameters doen dat ook. Upstream omzeilt bewust de optimizer-cache bij gedeelde thermische tanks. Een API-dry-run hoort geen levende optimizer-cache of resultaten te muteren.
- De upstreambestanden voor private opslag, signing, browser- en ingressguard, authenticatie, veilige HTTP/DB-clients en logrotatie zijn ongewijzigd. De add-onschema's geven `emhass_allowed_hosts` en `emhass_frame_ancestors` door aan de bestaande upstream-guard. Het private `DATA_PATH` blijft de bron voor `params.json`, `injection_dict.json` en `data_signing.key`. Een afwijkend `data_path` is alleen voor toegestane input. De tests bestrijken migratie, private rechten en atomic writes, resultaatimport, HMAC-validatie, bescherming tegen onbetrouwbare opgeslagen modellen, Host/Origin, CSP, trusted ingress en Bearer-authenticatie.
- In PR #1 zijn automatische validatie en expliciete releasepublicatie gescheiden. Automatische workflows hebben leesrechten en draaien de tests, schema- en Ruff-controles, en lokale builds zonder upload. Upstream publicatieworkflows krijgen op de kandidaat een repositoryvoorwaarde. Forkpublicatie gebruikt de bestaande workflow `Publish Docker` en is beperkt tot een handmatige run op de specifieke releasetag. Koppel de tag bij een latere promotie aan de gekwalificeerde commit. Beide Docker-architecturen moeten hun smoke-tests doorlopen voordat de release-manifesttag wordt geschreven. Configureer voor promotie de deployment environment `emhass-ems-release` met de gewenste reviewers.

## EMS-compatibiliteit

Broninspectie op [ErikT80/ems-appdaemon@3e691ea](https://github.com/ErikT80/ems-appdaemon/tree/3e691ea7474efc637b1fe4265d7c5d2d52f5e81e). Die repository is uitsluitend gelezen.

- De twee Indevolts hebben ieder 8.000 Wh, 2.400 W AC laden en ontladen en rendement 0,8944 in elke richting. De geplande configuratie gebruikt SOC 5–100%. AppDaemon geeft de AC-ontlaadlimiet aan EMHASS door als `2400 / 0.8944 = 2683.363` W. De kandidaat past voor deze opstelling dezelfde AC-limiet van 2.400 W toe.
- De thermische configuratie noemt 26,07 kWh/K, 0,1543 kW/K, 0,5 uur inertia, Carnot-factor 0,444, effectieve aanvoer 30 °C en 440–1.200 W elektrisch. De broncode noemt **5.000 W** thermisch plafond, tegenover **6.800 W** in de opdracht. De replay volgt 5.000 W en biedt `--thermal-cap 6800` voor een extra vergelijking. De productieparameters worden in deze PR niet gewijzigd. De runtime-kwalificatie in AppDaemon verwacht vier stappen bij live gebruik.
- De normale horizon is 288 stappen en de EMS leidt een verlenging tot 480 stappen af uit de EV-deadline en de beschikbare forecast. De AppDaemon-transportlaag gebruikt Bearer-authenticatie, geen redirects, en leest snapshot en plan per generatie terug. De kandidaat biedt `POST /action/naive-mpc-optim`, `GET /api/v1/last-run`, `GET /api/v1/plan`, `POST /action/publish-data` en de aparte dry-run met schema 1.1 waar upstream dat gebruikt.
- De latere EMS-PR moet de harde appliance-versiecheck in `common/mpc_plan.py` aanpassen. `AcceptedPlan.validate` accepteert bij appliance-bindingen nu alleen `emhass_version == "0.18.10"`. Kwalificeer `0.20.0+ems1` expliciet, behoud de versie voor rollback, en accepteer upstream `0.20.0` op zichzelf niet als bewijs dat beide patches aanwezig zijn. Test zowel `Optimal` als `Optimal (Incumbent)`, weiger relaxed voor dispatch en behoud controle op readbackgeneratie, plan-timegrid en appliance-signature. Leg gevalideerde image-digest en packageversie vast bij de native configuratie. Controleer de p95 voor de 480-stapshorizon tegen de concrete lead- en acceptatievensters van AppDaemon.
- Voor latere integratie passen `battery_discharge_availability` en `soc_floor` bij blokkades en gewenste reserve. Een hard SOC-doel kan import afdwingen. De bestaande herstelpaden verdienen een afzonderlijke kwalificatie bij SOC onder minimum. Per-fasegroepen kunnen de ruimte voor flexibele verbruikers modelleren. Bij 230 V komt 25 A overeen met ongeveer 5.750 W per fase, vóór belastingsmarge en andere stromen. L1 bevat batterij 1 en Growatt-PV, L2 batterij 2, Elga, wasmachine en droger, L3 EV, vaatwasser en SAJ-PV. Het groepsbudget modelleert belastingsruimte per tijdvak. Het model heeft geen afzonderlijke volledige import-/exportbalans of spanning/stroom per fase. Een batterij is alleen groepslid bij de ondersteunde AC-configuratie met één gemodelleerde omvormer. PV en inflexibele lasten vereisen doorgerekende beschikbare ruimte per fase, en negatieve ontlaadgewichten mogen alleen worden gebruikt als die ontlading betrouwbaar wordt uitgevoerd. De kandidaat zet deze uitbreidingen niet aan.

## Lokale uitvoering

Gebruik per branch een aparte worktree en een eigen `.venv`. De tests gebruikten Linux AMD64. De gerichte eerste rondes gebruikten CPython 3.12.14. Voor de tweede volledige ronde koos ik de eveneens door upstream ondersteunde CPython 3.13.5 om de afwijking in de CA-test onder de gebundelde 3.12-runtime te isoleren. Op een omgeving met beperkte CPU helpt het om BLAS en OpenMP op één thread te begrenzen.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OS=ubuntu-latest
uv sync --extra test
uv run --no-sync pytest -q -r s --junitxml=/tmp/emhass-tests.xml
uv run --no-sync ruff check .
uv run --no-sync ruff format --check --diff
uv run --no-sync python scripts/generate_openapi.py
git diff --exit-code -- src/emhass/static/openapi.json
```

Gerichte suites per featurebranch.

```bash
uv run --no-sync pytest -q tests/test_multi_battery_config.py \
  tests/test_multi_battery_optimization.py tests/test_multi_inverter_optimization.py
uv run --no-sync pytest -q tests/test_heat_topology_configured_loads.py \
  tests/test_runtime_bounds.py tests/test_optimization.py tests/test_utils.py \
  -k 'topology or min_on or minimum_on or minimum_power'
```

| Testuitvoering | Geslaagd | Gefaald | Overgeslagen | Aanvulling |
| --- | ---: | ---: | ---: | --- |
| Batterij- en omvormersuite, aparte branch | 285 | 0 | 0 | Inclusief tijdsafhankelijk groepsbudget met batterij. |
| Thermische featurebranch | 109 | 0 | 0 | 903 door de zoekexpressie gedeselecteerd. |
| Upstream-georiënteerde thermische branch | 109 | 0 | 0 | Zelfde featurecommit, afzonderlijke omgeving. |
| Kandidaat-release, private state en OpenAPI | 30 | 0 | 0 | Inclusief enabled, disabled en relaxed MPC. |
| Kandidaat-compiler, runtimegrenzen, release en OpenAPI op finale broncode | 655 | 0 | 0 | CPython 3.13.5, 1.712 subtests geslaagd. |
| Kandidaat-DST deel van de volledige suite | 7.626 | 0 | 42 | Daarnaast 70 verwachte xfails. |
| Overige tests in de volledige kandidaatsuite | 5.489 | 4 | 5 | Daarnaast 20 verwachte xfails. Twee van de vier failures zijn subtests van één proxytest. |
| Volledige kandidaatsuite, beide delen | **13.115** | **4** | **47** | Plus **90** verwachte xfails. |
| Kandidaat-runtime, browser, API en private opslag onder Python 3.12 | 1543 | 1 | 1 | Windows-junctiontest overgeslagen op Linux. |
| Vroege schone 0.20-baseline onder Python 3.12 | 2278 | 0 | 0 | 70 verwachte xfails. De volledige run is afgebroken om de kandidaat te prioriteren. |
| Vroege oude productie onder Python 3.12 | 2331 | 0 | 0 | 70 verwachte xfails. De volledige run is afgebroken om de kandidaat te prioriteren. |

De gefaalde securitytest is `TestDatabaseFlagReaders::test_only_a_regular_file_or_a_folder_is_loaded`. De gebundelde CPython 3.12.14/OpenSSL-omgeving telt twee CA's in plaats van één. Dezelfde ongewijzigde test faalt afzonderlijk op de schone officiële release en slaagt op beide checkouts op systeem-Python 3.13.5. Er zijn geen productiecontroles aangepast om dit resultaat te beïnvloeden.

De overshoottest `tests/test_optimization.py::TestOptimization::test_overshoot_gate_follows_the_source_lag` faalde op dezelfde manier op kandidaat en officiële 0.20.0 onder Python 3.13.5. De solver bereikt vóór de ingestelde limiet een geldig incumbent met een gemelde MIP-gap. De test eist `Optimal` en ziet `Optimal (Incumbent)`. De solverstatus en assertion blijven intact.

De overlaptest `tests/test_ha_reply_bounds.py::TestHistoryRequestsAndPublishOrder::test_an_overlapping_publish_does_not_end_the_other_one` telde tijdens de lange run één POST anders dan de testfixture verwachtte onder de korte timinglimiet. Dezelfde test slaagde in de gerichte herhaling op beide checkouts. De afzonderlijke suite `tests/test_ha_reply_bounds.py` slaagde daar ook met 164 tests en 132 subtests.

De HTTP- en HTTPS-subtests van `tests/test_retrieve_hass.py::TestDatabaseReadLimits::test_a_read_through_a_trickling_proxy_is_cut_at_the_deadline` faalden identiek op beide checkouts. De Cloud-shell zet zowel lowercase als uppercase proxyvariabelen. De test zet alleen uppercase naar zijn eigen loopbackfixture. Beide varianten slagen als de lowercase variabelen uitsluitend voor die lokale, zelfvoorzienende test worden weggelaten:

```bash
env -u http_proxy -u https_proxy uv run --no-sync pytest -q \
  tests/test_retrieve_hass.py::TestDatabaseReadLimits::test_a_read_through_a_trickling_proxy_is_cut_at_the_deadline
```

De vier failures blijven meetellen in de volledige run. De volledige run begon voor de laatste aanscherping van de controle op bronvermogen. De gerichte suite van 655 tests en de afzonderlijke thermische suites zijn op de definitieve compilerbron uitgevoerd.


De volledige kandidaatsuite draaide op CPython 3.13.5 in twee complementaire delen. De twee contexten hebben eigen pytest-mappen en XML-rapporten.

```bash
mkdir -p /tmp/emhass-qualification
uv run --no-sync pytest -q -r s --basetemp=/tmp/emhass-qualification/dst \
  --junitxml=/tmp/emhass-qualification/dst.xml tests/dst_1189
uv run --no-sync pytest -q -r s --basetemp=/tmp/emhass-qualification/rest \
  --junitxml=/tmp/emhass-qualification/rest.xml --ignore=tests/dst_1189 tests
```

Ruff check en format slaagden. OpenAPI is opnieuw gegenereerd uit upstream-routekaart en definities. De lokale HTTP-smoke op de projectomgeving gebruikte de echte Gunicorn-app en een loopback-HA-stub. Hij slaagde voor Bearer-token geldig/ongeldig/ontbrekend, ingressweigering voor een externe peer, 0600-rechten, verwijdering van verouderde statebestanden, dry-run, live MPC, dezelfde generatie voor last-run en plan, expliciete publicatie, afwezigheid van automatische publicatie, configbehoud en een ongewijzigde signing key na restart.

```bash
uv run --no-sync python scripts/smoke_ems_native.py
```
 De eerste reeks lokale runs werd afgebroken toen de Docker-opslag de schijf vulde. Die resultaten tellen niet als kwalificatie. Een asynchrone kandidaat-test vertrouwde op een ontbrekende pytest-plugin. De test gebruikt nu dezelfde `asyncio.run`-aanpak als de omringende tests en voert de assertions uit.

### Replay

Voer vanaf iedere worktree hetzelfde script uit met de eigen projectomgeving.

```bash
uv run --no-sync python /pad/naar/kandidaat/scripts/replay_ems_mpc.py > /tmp/replay.jsonl
```

De replay gebruikt synthetische EMS-forecasts en een vaste klok. Hij rijdt het bestaande geauthenticeerde dry-run-endpoint via de Quart-testclient en gebruikt testdata voor de Home Assistant-input. Vergelijk de status, kosten, import/export, vermogens- en SoC-reeksen, warmtepompstarts, temperaturen, applianceprofielen, schema en looptijden uit de JSON-regels. Een `Optimal (Incumbent)` gebruikt een feitelijk behaalde oplossing voor een solver met tijdlimiet. Vergelijk optimaliteit met aandacht voor de best bound en MIP-gap. De replay gebruikt opgeslagen tijdzoneconfiguratie zoals de EMS. De aanvullende proef met een tijdzoneoverride in de oude versie reproduceerde een `UnknownTimeZoneError`; die override staat niet in de huidige EMS-payload.

De eerste meetreeks gebruikte een solverlimiet van 20 seconden en slechts voor het eerste tijdvak een thermische bovengrens. De vergelijkingsreeks daaronder volgt de daadwerkelijke EMS-vorm, met een onder- en bovengrens voor ieder tijdvak.

| Scenario | Kosten oud | Kosten kandidaat | Import/export oud (kWh) | Import/export kandidaat (kWh) | Request oud / kandidaat (s) |
| --- | ---: | ---: | --- | --- | --- |
| normal-288 | 1.907689 | 1.916752 | 88.191 / 3.824 | 88.327 / 3.795 | 23.27 / 23.21 |
| extended-480 | 0.921266 | 1.704447 | 150.908 / 4.147 | 149.287 / 1.507 | 24.98 / 23.94 |
| nearly-empty | 2.497351 | 2.497351 | 87.469 / 3.172 | 87.469 / 3.172 | 17.23 / 18.93 |
| nearly-full | 0.153226 | 0.153226 | 90.116 / 4.875 | 90.116 / 4.875 | 22.37 / 21.29 |
| blocked | 1.918299 | 1.918299 | 88.370 / 3.760 | 88.370 / 3.760 | 23.72 / 21.07 |
| directional | 1.907689 | 1.912283 | 88.191 / 3.824 | 88.302 / 3.723 | 23.14 / 22.94 |
| sequence-in-progress | 1.880614 | 1.880614 | 87.816 / 3.795 | 87.816 / 3.795 | 22.75 / 23.11 |
| thermal-off | 1.913801 | 1.913801 | 88.321 / 3.737 | 88.321 / 3.737 | 24.53 / 23.21 |
| thermal-horizon-end | 2.691060 | 2.691060 | 15.715 / 9.004 | 15.715 / 9.004 | 2.43 / 2.43 |
| rolling-15m | 1.921348 | 1.921348 | 88.393 / 3.795 | 88.393 / 3.795 | 23.02 / 22.70 |
| dst-fall-back | 1.907689 | 1.907689 | 88.191 / 3.824 | 88.191 / 3.824 | 21.77 / 22.83 |
| dst-spring-forward | 1.907689 | 1.907689 | 88.191 / 3.824 | 88.191 / 3.824 | 23.41 / 22.68 |


Beide versies hielden de AC-ontlaadlimiet op maximaal 2.400 W, met nul cross-flow en nul te korte nieuwe warmtepompruns in de haalbare scenario's. De 288-stappenreplay inclusief beide DST-overgangen behield de UTC-tijdas en schema 1.1. De huidige directionele blokkade heeft eerst effect op 0.20.0. De oude versie negeerde het nieuwe veld. De synthetische infeasible case gaf bij beide versies `Infeasible` en geen bruikbaar plan. De horizon-eindcase hield de warmtebron uit en kostte op beide exact 2,691060. De lokale tests forceren daarnaast een echte relaxed hersolve om te verifiëren welke constraints behouden blijven en welke waarschuwingen voor thermische minimumduur worden afgegeven.

De 480-stappenvergelijking met 20 seconden solverlimiet gaf op beide een `Optimal (Incumbent)`. De solver rapporteerde een MIP-gap van 139,25% op oud en 29,30% op de kandidaat. Het kostenverschil op die tijdlimiet is daarom geen bewijs van een economische regressie of gelijkwaardigheid. Bij een tweede run met 90 seconden solverlimiet gaven beide builds `Optimal`, kosten 2,165863, import 151,174876 kWh en export 3,806713 kWh. Beide haalden het ingestelde eind-SOC-paar en planden 197 ON-stappen met 22 starts. De kandidaataanvraag duurde in deze run 80,31 seconden en de oude 60,41 seconden, met andere jobs op dezelfde Cloud-machine. Een afzonderlijke timing-kwalificatie op de HA-host blijft nodig vóór dispatch. Met beide forkopties uit kwam de 60-stappenproef op schoon upstream en de kandidaat overeen in kosten, import/export, comfort, warmteplanning en alle drie applianceprofielen. De droge rolling replay bevriest opeenvolgende tijdvakken. Cachehit en -invalidatie zijn in levende optimizer-tests gecontroleerd.

Met een comfortband van 19,3–21,0 °C op ieder tijdvak en een solverlimiet van 90 seconden gaven beide builds in alle drie volgende scenario's `Optimal`. De kosten, import/export, batterijtrajecten, gemodelleerde starts en sequenties kwamen overeen. Er waren nul cross-flowstappen, nul te korte nieuwe warmtepompruns en nul overschrijdingen in 576 respectievelijk 960 gecontroleerde comfortgrenzen. De lopende wasmachinesequentie zette bij stap 0 haar suffix voort vanaf het interne nulvermogensinterval, zonder herstart. Alle drie apparaten haalden hun deadline en de maximale afwijking van het verwachte sequentieprofiel was 0 W.

| Scenariorun met volledige comfortband | Kosten beide | Import/export beide (kWh) | Request oud / kandidaat (s) |
| --- | ---: | --- | --- |
| 288 kwartieren | 1,796050 | 89,429148 / 5,065960 | 47,90 / 42,81 |
| 480 kwartieren | 2,051198 | 152,457490 / 5,077306 | 83,07 / 82,20 |
| Lopende wasmachinesequentie | 1,756357 | 88,846438 / 5,065960 | 52,30 / 54,12 |



### Docker

```bash
docker build --platform linux/amd64 --build-arg TARGETARCH=amd64 \
  --build-arg BUILD_VERSION=v0.20.0-ems1 -t emhass-ems-candidate:amd64 .
bash .github/scripts/smoke_emhass_thermal_test.sh emhass-ems-candidate:amd64
docker build --platform linux/arm64 --build-arg TARGETARCH=aarch64 \
  --build-arg BUILD_VERSION=v0.20.0-ems1 -t emhass-ems-candidate:aarch64 .
bash .github/scripts/smoke_emhass_thermal_test.sh emhass-ems-candidate:aarch64
```

De AMD64-build slaagde lokaal met de Cloud-CA als BuildKit-secret. De standaardbuild zonder die CA stopte bij `uv python install` met `UnknownIssuer`. De beheeromgeving gebruikt Docker VFS. Deze kon de image bij beide startpogingen wegens onvoldoende schijfruimte niet naar een containerlaag kopiëren. Een ARM64-build op deze AMD64-host haalde de base-image op, maar stopte met `exec format error` bij de eerste `RUN`. Een native ARM64-runner of werkende emulatie is nodig voor die lokale check. De lokaal gebouwde AMD64-image is na de mislukte startpogingen verwijderd om de testomgeving te herstellen. GitHub Actions leverde aanvullend een geslaagde build en uitgebreide smoke-test voor beide architecturen op kandidaatrevisie `f1d3b17f`, met dezelfde verpakte runtimecode als de finale kandidaat. Dit vervangt de lokale containerkwalificatie niet. [GitHub Actions](https://github.com/ErikT80/emhass/actions/runs/47917799855)

Het lokale BuildKit-commando met de Cloud-CA gebruikt een tijdelijke kopie van de Dockerfile. Het laat het certificaat buiten de image en houdt TLS-verificatie actief.

```bash
dockerfile=$(mktemp /tmp/emhass-Dockerfile.XXXXXX)
sed -e 's@^RUN uv python install@RUN --mount=type=secret,id=proxy_ca,required=true SSL_CERT_FILE=/run/secrets/proxy_ca uv python install@' \
  -e 's@^RUN apt-get update@RUN --mount=type=secret,id=proxy_ca,required=true export SSL_CERT_FILE=/run/secrets/proxy_ca \&\& apt-get update@' \
  Dockerfile > "$dockerfile"
docker build -f "$dockerfile" --secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt \
  --platform linux/amd64 --build-arg TARGETARCH=amd64 \
  --build-arg BUILD_VERSION=v0.20.0-ems1 -t emhass-ems-candidate:amd64 .
rm -f "$dockerfile"
```


## Migratie en rollback

1. Bewaar vóór het onderhoudsvenster de oude image met tag én digest, inclusief een lokaal beschikbare kopie als rollback zonder registry nodig is. Exporteer een Supervisor-back-up met de add-onconfiguratie en de volledige oude private `/data`. Bevestig dat `/config/config.json` in de back-up zit. Bewaar de API-token en signing key als secrets.
2. Gebruik eerst een geïsoleerde testinstance. De add-on blijft **EMHASS Thermal Test**, slug `emhass-thermal-test`, image `ghcr.io/erikt80/emhass`, API 5001 → 5000 en ingress 8099. Gebruik `/config/config.json` als configuratie en een gekopieerde eigen private `/data`. Zorg dat AppDaemon de enige writer blijft en controleer opgeslagen `continual_publish: false` vóór activering.
3. Na de start controleer je de Bearer-token, Supervisor-ingress, private JSON-bestanden en bestandsrechten, resultaatimport en dezelfde signing key na een restart. Houd invoer-CSV's in de ingestelde inputdirectory. Plan een refit als een oud model niet vertrouwd kan worden. Voer een geauthenticeerde dry-run uit en controleer het schema en de fysieke constraints. Kwalificeer daarna het echte MPC- en terugleespad vóór dispatch.
4. Houd tijdens rollback de writer gepauzeerd. Stop de kandidaat, zet de oude image terug en herstel **de oude private data én configuratie** uit dezelfde back-up vóór de eerste start. Laat de oude versie uitsluitend met die oude state werken. Start AppDaemon pas weer nadat authenticatie, status, plan-timegrid, freshness en versie tegen de oude generatie zijn gecontroleerd.
