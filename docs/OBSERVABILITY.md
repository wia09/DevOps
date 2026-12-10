# Megfigyelés, SLI és SLO

## Jelek és mérési határ

Az API `/metrics` végpontja Prometheus-szöveget ad. A metrikák közé kizárólag normalizált útvonal és státuszkód kerül; rendelési ID és token nem label. A HTTP-számlálók folyamatmemóriában vannak és API-újraindításkor nullázódnak. A `rate` kezeli a resetet. A feladatsor és az üzleti SLO a tartós adatbázisból származik.

| Jel | Mit mutat? |
| --- | --- |
| `maison_http_requests_total{route,method,status}` | API- és ismeretlen útvonalak forgalma; statikus fájlok, health, ready és metrics nélkül |
| `maison_http_duration_seconds` | Az előbbi kérések válaszidejének histogramja |
| `maison_jobs{state}` | Pending, processing, dead és done feladatok aktuális száma |
| `maison_worker_heartbeat_age_seconds` | Az utolsó worker-életjel óta eltelt másodpercek |
| `maison_oldest_unfinished_seconds` | A legrégebbi befejezetlen rendelés kora |
| `maison_slo_eligible_orders` | Az elmúlt 30 nap legalább 30 másodperces rendeléseinek száma |
| `maison_slo_good_orders` | Ezek közül a 30 másodpercen belül teljesített rendelések száma |

A JSON-naplók a `http_request`, `order_accepted`, `job_done`, `job_retry`, `api_db_error` és `admin_retry` eseményeket adják. A kérés-ID a HTTP-válaszban is szerepel. A rendelési ID az API és worker eseményei közötti korrelációt segíti. Naplórotáció: fájlonként 5 MB, legfeljebb 3 fájl komponensenként. A tanulási célú projekt nem épít központi logtárolót vagy trace-backendet.

## SLO-szerződés

| SLI | Cél | Ablak és nevező |
| --- | --- | --- |
| HTTP kiszolgálás nem 5xx válasszal | ≥ 99,5% | 30 nap, az API-metrikába számolt összes kérés; várható 4xx üzleti visszautasítás kiszolgált kérésnek számít |
| API P95 válaszidő | ≤ 300 ms | 5 perces gördülő ablak; az előbbi API-kérések |
| Rendelés teljesítése 30 mp-en belül | ≥ 99% | 30 nap, minden elfogadott, legalább 30 mp-es rendelés; a hibás és beragadt is a nevezőben marad |

A HTTP cél mellett külön üzleti SLO szükséges: egy elfogadott, de soha fel nem adott rendelés nem sikeres üzleti eredmény. A szándékos hibabefecskendezés nincs utólag kivéve az üzleti nevezőből. Üres minta esetén a dashboard „No data” / nem értelmezett értéket mutat, nem mesterséges 100%-ot.

Példalekérdezések:

```promql
100 * sum(rate(maison_http_requests_total{status!~"5.."}[30d]))
  / sum(rate(maison_http_requests_total[30d]))

histogram_quantile(0.95,
  sum by(le)(rate(maison_http_duration_seconds_bucket[5m])))

100 * maison_slo_good_orders / maison_slo_eligible_orders
```

A Grafana az operatív HTTP rendelkezésreállást 5 perces nézetben mutatja; a 30 napos SLO-értékeléshez a fenti hosszabb ablak kell. Prometheus 30 napig őriz adatot a volume-ján. Új telepítés után még nincs 30 napnyi megfigyelés.

## Dashboard és riasztás

Indítás: `scripts/dev.ps1 monitoring`. A Gitből provisionált dashboard nyolc panelt tartalmaz: API target, HTTP sikerarány, P95, üzleti SLO, feladatsor, HTTP státuszok, worker-életjel és legrégebbi rendelés. A `monitoring/alerts.yml` négy szabálya API-kiesést, worker-életjel elmaradását, dead lettert és elhúzódó rendelést jelez.

```powershell
docker compose --env-file deploy/dev.env -f compose.yaml -f compose.monitoring.yaml logs --tail 50 prometheus
docker compose --env-file deploy/dev.env logs --tail 100 api worker
```

A Prometheus `/alerts` felületén a pending/firing állapot megfigyelhető. Nincs e-mailes vagy fizetős értesítési integráció. A helyi ellenőrzés külön rögzíti az up targetet, a valódi lekérdezések eredményét és egy riasztási kísérletet.

## A mérésből levonható következtetés

A teljes verification script 100 szekvenciális katalóguskérést tesz egy helyi Docker stack ellen. A p95, hibaszám, konkurencia és kérelmek száma a JSON-jelentésben szerepel. Ez kis mintás smoke/latency mérés, nem csúcsterhelési vagy 30 napos rendelkezésreállási bizonyíték. A recovery mérése külön, ismert hibatípussal fut; az RTO az új környezetbe visszatöltéstől a készenléti ellenőrzésig tart.
