# Validatie EMHASS 0.20.0 voor de EMS-fork

## Status

Releasecandidate voor review in [PR #1](https://github.com/ErikT80/emhass/pull/1). Publicatie blijft een afzonderlijke handeling die expliciete goedkeuring van de exacte commit vereist. De aparte EMS-versiepoort blijft onderdeel van de uitrolkwalificatie. Upstream is tag `v0.20.0`, commit `02717ec4685ab1c30067c44b8ee7de73dc6c7e75`. De productiebaseline is tag `v0.18.10-ems1`, commit `f0df3b9ea9d178b1ccd727fc0d055a1bbc89a781`. De kandidaat meldt `0.20.0+ems1` in Python en in de bestaande API-versievelden. De beoogde add-on- en imagetag is `v0.20.0-ems1`. De lokaal gebouwde wheel bevat `Version: 0.20.0+ems1`.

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
- De validatieworkflow draait met leesrechten en bouwt beide architecturen met `push: false`. In de fork-instellingen staan `publish_docker.yaml`, `publish_docker-test.yaml`, de historische `publish_emhass_thermal_test.yml` en `trigger-addon.yaml` op `disabled_manually`. Daardoor blijven de upstream-workflowbestanden op `master` intact en zijn ook oudere publisher-ingangen uitgeschakeld. Voor deze kandidaat is de afzonderlijke handmatige route beschreven onder Publicatie.

## EMS-compatibiliteit

Broninspectie op EMS `main` bij `a17c04c4c42dd067c62ea1b7e29bb42792dcbd94`. `parity_values` gebruikt het thermische model uit de door Home Assistant teruggegeven configuratie en voegt de gemeten starttemperatuur, resterende warmte, comfortreeks en actuele ON-duur toe. De YAML-bestanden zijn versieexporten van die configuratie. De werkelijk geïnstalleerde HA-scripts en live sensorwaarden vallen buiten deze Git-verificatie. [EMS main](https://github.com/ErikT80/ems-appdaemon/tree/a17c04c4c42dd067c62ea1b7e29bb42792dcbd94)

- De twee Indevolts hebben ieder 8.000 Wh, 2.400 W AC laden en ontladen en rendement 0,8944 in elke richting. De geplande configuratie gebruikt SOC 5–100%. AppDaemon geeft de AC-ontlaadlimiet aan EMHASS door als `2400 / 0.8944 = 2683.363` W. De kandidaat past voor deze opstelling dezelfde AC-limiet van 2.400 W toe.
- De gezaghebbende bron is `.homeassistant/scripts/ems_thermal_configuration.yaml`. Het Elga-model gebruikt **6.800 W thermisch, 440–1.130 W elektrisch**, continu modulerend, Carnot-factor 0,444, effectieve aanvoer 30 °C en minimaal vier ON-intervallen (één uur). Opslag `living` gebruikt 26,07 kWh/K, 0,1543 kW/K en 0,5 uur inertie. De richting is `elga → living`, met append-modus. De comfortinstellingen zijn Europe/Amsterdam, terugvaldoel 18 °C, geen vaste terugvalondergrens, maximum 21 °C en comfortboete 1,0. Het oudere rapport haalde 5.000 W en 1.200 W uit een historische configuratie. De correctie volgt de centrale YAML. [Thermische configuratie op EMS main](https://github.com/ErikT80/ems-appdaemon/blob/a17c04c4c42dd067c62ea1b7e29bb42792dcbd94/.homeassistant/scripts/ems_thermal_configuration.yaml)
- De actuatorpolicy staat MPC toe met live thermostatische dispatch en coördinatorcorrectie uit. De configuratie specificeert een voetpunt van 15,5 °C voor uit en 32 °C vanaf 95% nominaal, bereik 15–37 °C met 0,5 °C stap, 13,35 L/min, 1,03 °C sensoroffset, 80 W activiteitsdrempel, bevestiging na 30 s actief en 120 s inactief, en 22 W binnenunit-standby in de huishoudelijke basislast. De elektrische grens betreft de buitenunit. De EV-configuratie gebruikt 14,1 kWh, AC-rendement 0,834 en laadgrenzen 1.380–3.680 W. De native payload gebruikt kwartieren, `continual_publish: false` en `method_ts_round` op `first` voor actueel en `nearest` voor voorspellend. De replays gebruiken de productieplafonds met synthetische meet- en laadprofielen.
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

### Gecorrigeerde MPC-replay en netrichting

Dezelfde dry-run-payload is door beide releases verwerkt op CPython 3.12. De thermische configuratie wordt uit de vastgelegde EMS-Git-revisie gelezen. Vraagprofielen, PV, ingangs-SOC, weersreeks en comfortband van 19,3–21,0 °C zijn deterministische testdata. De stroomtarief-stresstest gebruikt een aparte, synthetische daglichtreeks. Het actieve apparaat heeft twee uitgevoerde stappen en begint bij het interne nulvermogensinterval.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --no-sync python \
  /pad/naar/kandidaat/scripts/replay_ems_mpc.py --ems-repo /pad/naar/ems-appdaemon \
  --ems-ref a17c04c4c42dd067c62ea1b7e29bb42792dcbd94 --solver-timeout 180 \
  --case normal-288 --case extended-480 --case sequence-in-progress \
  --case saldering-daylight-premium > /tmp/replay.jsonl
```

| Scenario | Kosten beide | Import / export beide (kWh) | Request oud / kandidaat (s) | Gelijktijdige import/export |
| --- | ---: | --- | --- | ---: |
| 288 kwartieren | 2,347550 | 91,233278 / 5,800403 | 8,77 / 8,67 | 0 |
| 480 kwartieren | 3,018058 | 154,365580 / 5,800403 | 18,06 / 17,48 | 0 |
| Lopende apparaatsequentie | 2,313748 | 90,752718 / 5,800403 | 6,30 / 6,34 | 0 |
| Daglichtbonus onder saldering | −1,487265 | 15,982418 / 9,618750 | 0,35 / 0,34 | 0 |

Alle replays gaven `Optimal`. Beide versies respecteerden 1.130 W elektrisch, de kwartiercomfortgrenzen en de apparaatdeadlines zonder profielafwijking. De actieve sequentie werd vanaf stap 0 voortgezet. De 480-kwartierenreplay omvatte 960 comfortcontroles zonder overschrijding.

De EMS-tarieffunctie en configuratie zijn samen uitgevoerd op de vastgelegde revisie. Bij €0,10/kWh wholesale geeft de actieve salderingslogica €0,25185/kWh import en nachtexport en €0,26385/kWh dagexport. De bonus is 10% van wholesale plus €0,02 leveranciersvergoeding, exclusief energiebelasting. Het beleidsomslagpunt in EMS is 1 januari 2027 om 00.00 uur in Amsterdam en kiest het regime op het leveringskwartier. De afzonderlijke tarieftests controleren ook die omslag. De stresstest bevat 32 kwartieren met dagexport boven importprijs. Per release kwamen 30 import- en 30 exportkwartieren voor, zonder overlap. De controle gebruikt `P_grid_pos` en `P_grid_neg` afzonderlijk, met 0,01 W tolerantie. In beide CVXPY-modellen zorgt de binaire variabele `D` dat de importlimiet met `D` en de exportlimiet met `1 − D` wordt vermenigvuldigd. De relaxed retry gebruikt dezelfde netconstraints. De aanvullende containersmoke controleert het prijsverschil in een vastlastscenario zonder productie of opslag.

De gerichte EMS-tests voor tarieflogica en runtimevoorbereiding gaven 48 geslaagde tests en 6 geslaagde subtests. De oude synthetische resultaten met de historische verwarmingsplafonds staan in de documentatiegeschiedenis.

### Publicatie

De kandidaat heeft een afzonderlijk promotiescript. `--check` controleert de schone checkout en overeenkomende PR-head, een geslaagde push-validatie op die SHA, de uitgeschakelde publishers, de verwachte productiedigest en een expliciete HTTP 404 op de nieuwe releasetag. Alleen `--publish` op de expliciet goedgekeurde SHA bouwt vanuit een Git-archief, rooktest beide architecturen en publiceert naar GHCR. De operator heeft Docker-write-toegang en werkende ARM64-emulatie nodig. Het script maakt geen Git-tag of GitHub-release.

```bash
scripts/publish_ems_image.sh --check "$(git rev-parse HEAD)"
```

Het enige release-aliasdoel is `ghcr.io/erikt80/emhass:v0.20.0-ems1`. De architectuurimages gebruiken unieke controlelabels. De manifestlijst gebruikt de achterliggende digests. Het script schrijft nergens naar een bestaande productietag of naar `latest` en stopt als de doeltag al bestaat. De huidige productiedigest is `sha256:b8f579547f3aa9898c12fc27ea13b33584ebec36bab66bd539d8ffbd8499f9d3`. GHCR-tagcontrole en manifestpublicatie vormen geen atomaire registry-transactie. Laat één bevoegde operator publiceren en voorkom concurrerende rechtstreekse registry-writes met andere credentials.

### Docker

```bash
docker build --platform linux/amd64 --build-arg TARGETARCH=amd64 \
  --build-arg BUILD_VERSION=v0.20.0-ems1 -t emhass-ems-candidate:amd64 .
bash .github/scripts/smoke_emhass_thermal_test.sh emhass-ems-candidate:amd64
docker build --platform linux/arm64 --build-arg TARGETARCH=aarch64 \
  --build-arg BUILD_VERSION=v0.20.0-ems1 -t emhass-ems-candidate:aarch64 .
bash .github/scripts/smoke_emhass_thermal_test.sh emhass-ems-candidate:aarch64
```

De AMD64-build slaagde lokaal met de Cloud-CA als BuildKit-secret. De standaardbuild zonder die CA stopte bij `uv python install` met `UnknownIssuer`. De beheeromgeving gebruikt Docker VFS. Deze kon de image bij beide startpogingen wegens onvoldoende schijfruimte niet naar een containerlaag kopiëren. Een ARM64-build op deze AMD64-host haalde de base-image op, maar stopte met `exec format error` bij de eerste `RUN`. Een native ARM64-runner of werkende emulatie is nodig voor die lokale check. De lokaal gebouwde AMD64-image is na de mislukte startpogingen verwijderd om de testomgeving te herstellen. GitHub Actions leverde aanvullend een geslaagde build en uitgebreide smoke-test voor beide architecturen op kandidaatrevisie `f1d3b17f`, met dezelfde verpakte runtimecode als de finale kandidaat. Daarna zijn beide architectuursmokes, de volledige gehoste regressiesuite en codekwaliteit geslaagd op `5775e68f`. Oudere afgebroken runs waren vervangen door nieuwere revisions. De checks op PR #1 tonen de validatie van de actuele kandidaatcommit. [Basisvalidatie](https://github.com/ErikT80/emhass/actions/runs/47921152679) · [Controles voor PR #1](https://github.com/ErikT80/emhass/pull/1/checks)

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
