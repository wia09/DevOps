# Maison Orders – DevOps projektmunka

[![GitHub CI](https://github.com/wia09/DevOps/actions/workflows/ci.yml/badge.svg)](https://github.com/wia09/DevOps/actions/workflows/ci.yml)

**Továbbfejlesztett v1.2.0 – 2026. december 13.:** 20 egységteszt, 4 CI-böngészőteszt, valódi kódverzió-rollback, kétadatbázisos helyreállítás függő munkával, és összeomlást túlélő GitOps-zárolás. A három kötelező minimum és mind a tíz értékelési terület megfeleltetése a [beadhatósági jegyzőkönyvben](docs/READINESS.md), az új gépi összefoglaló a [továbbfejlesztési bizonyítékoknál](evidence/hardening-2026-12-13/review.json) található. A lezárt [AI-szakmai felülvizsgálat](docs/AI_REVIEW.md) konkrét döntéseket, bizonyítékokat és az ellenőrző szerzőségét rögzíti.

Repository: [wia09/DevOps](https://github.com/wia09/DevOps). A kibővített rendelési központ távoli Linux CI-je [sikeresen lefutott](https://github.com/wia09/DevOps/actions/runs/49122270988), 20 egységteszttel, 4 Chromium-böngészőteszttel, teljes integrációs és helyreállítási ellenőrzéssel, security-kapuval és SBOM-mal. A letöltött eredménycsomag és a hash ellenőrzése az [evidence/remote/v1.2.0](evidence/remote/v1.2.0/ci-run.json) alatt is megmarad a GitHub-artifact lejárata után.

A [v1.2.0 kiadás](https://github.com/wia09/DevOps/releases/tag/v1.2.0) publikálása és automatikus staging promotionje is sikeres. A [registry/GitOps bizonyíték](evidence/remote/v1.2.0/gitops-registry.json) igazolja, hogy a staging a vizsgált, publikált image-et futtatja, és a watch mód a manuálisan leállított API-t is visszahozta. A kiadásnál az SBOM, security-döntés, felületi és működési ellenőrzési eredmények külön is letölthetők.

Egy mobilwebáruház rendeléseit feldolgozó, helyben futtatható demonstráció. A vásárló készüléket rendel, a rendszer készletet foglal, tartós háttérfeladatot hoz létre, majd egy szállítószolgáltatás helyi szimulátorától nyugtát kér. Kiesés esetén automatikus újrapróbálás és ellenőrzött helyreállítás következik.

A projekt a korábbi Maison Phone webáruház témájából indul ki. **Önálló implementáció**: a korábbi Symfony/Vue alkalmazás kódját, adatbázisát, kulcsait és külső szolgáltatásait nem igényli. Egyéni projektként, AI támogatásával készült; a hallgatói szakmai ellenőrzést az [AI-dokumentáció](docs/AI_REVIEW.md) segíti.

## Mit mutat be a beadandó?

A kurzus feladata egy érdemi alkalmazás **reprodukálható fejlesztési és üzemeltetési folyamatának** kialakítása. Itt a rendelésfeldolgozás adja az üzleti rendszert; a projektmunka ezen felül tesztelést, konténeres csomagolást, biztonsági kaput, deklaratív telepítést, GitOps-egyeztetést, megfigyelést és kipróbált helyreállítást tartalmaz.

A rendszer több az alapvető CRUD-nál: tranzakciós készletfoglalás, outbox, tartós feladatsor, időkorlátos munkafoglalás, exponenciális újrapróbálás, idempotens szállítói integráció és adminisztrátori újraindítás működik benne. Nincs valódi fizetés vagy kiszállítás.

## Gyors indítás Windows alatt

Előfeltétel: Git és működő **Docker Desktop Linux konténerekkel**, Docker Compose V2 vagy újabb. Az első indítás internetet igényel az image-ekhez; fizetős felhőszolgáltatás nem szükséges. A Docker Desktop kapjon legalább 2 CPU-t és 2 GB memóriát. A teljes megfigyelési csomaghoz 4 GB ajánlott.

Windows alatt rövid, ékezetmentes elérési út javasolt, például `E:\DevOps`. A helyi Docker Desktop Hyper-V host-megosztása az ékezetes `házik` könyvtárban végzett klónpróbán elakadt; a tiszta reprodukciós ellenőrzés ezért külön, ékezetmentes útvonalú klónból futott.

```powershell
cd E:\DevOps
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 up
```

A script véletlen adminisztrátori titkot készít a Gitből kizárt `.secrets/dev/admin_token` fájlba, felépíti az image-et és megvárja a szolgáltatások készenlétét. A `Bypass` csak az adott PowerShell-folyamatra vonatkozik; gépszintű házirendet nem módosít.

Nyisd meg: **http://localhost:8080**. A **Készülékek** nézetben állíts össze akár többtermékes kosarat, majd kitalált vásárlói jelöléssel küldd el. A **Rendelések** nézetben a háttérfeldolgozás és a szállítói azonosító követhető; siker esetén az állapot „Teljesült”.

```powershell
# Automatikus egységtesztek Dockerben, host Python nélkül
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 test

# Külön staging hálózat, titok, adat-volume és port
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 up staging

# Opcionális Prometheus és Grafana a dev környezethez
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 monitoring
```

| Szolgáltatás | Helyi cím |
| --- | --- |
| Dev alkalmazás | http://localhost:8080 |
| Staging alkalmazás | http://localhost:8082 |
| Grafana dashboard | http://localhost:3000/d/maison-orders |
| Prometheus | http://localhost:9090 |
| Readiness és verzió | http://localhost:8080/readyz |
| Metrikák | http://localhost:8080/metrics |

A Grafana helyben, csak olvasó nézetben használható belépés nélkül. Minden publikált port a `127.0.0.1` címhez kötött. A szállítószimulátorhoz kizárólag a Compose belső hálózatán lehet hozzáférni.

Linux/macOS alatt: `sh scripts/bootstrap.sh dev`, majd ugyanazok a `docker compose` parancsok használhatók. A fejlesztői script Windows Docker Desktopon a Hyper-V és WSL2 host-megosztási útvonalát is felismeri.

## A felület bemutatása

Az alkalmazás öt összefüggő nézetből áll:

- **Áttekintés:** élő API-, adatbázis- és workerállapot, teljesült/várakozó/hibás feladatok és valós, 30 napos teljesítési SLI.
- **Készülékek:** készletet mutató katalógus, többtermékes kosár, mennyiségek és végösszeg. Az árakat és a készletet a szerver is ellenőrzi.
- **Rendelések:** szűrhető saját rendeléslista, tételes összegzés, feldolgozási lépések, bizonylat és biztonságos ismételt beküldés.
- **Bemutatóműhely:** kattintással indítható sikeres folyamat, idempotencia-ellenőrzés és hibás többtételes rendelés visszagörgetése, majd javítása. A válaszok valódi HTTP-kérésekből származnak.
- **A projekt működése:** architektúra, kiadási folyamat és közvetlen hivatkozások a tesztekhez, kiadásokhoz, dashboardhoz és bizonyítékokhoz.

Részletes, néhány perces bemutatási sorrend: [felületi útmutató](docs/UI.md). A műhely valódi, készletet fogyasztó próbarendeléseket készít a helyi adattárban; a hibás és az ismételt kérés nem fogyaszt új készletet. Külső frontendcsomag, CDN, fizetés és személyes adat nem szükséges.

![Az ötnézetes rendelési központ áttekintése](evidence/local/ui/overview.jpg)

## Teljes reprodukció és bizonyítékgyűjtés

Ehhez a Docker mellett **Python 3.12+** is kell a gazdagépen; külső Python-csomag telepítése nem szükséges. Windows alatt a `py`, Linux alatt a `python3` parancsot használd.

```powershell
py scripts/verify.py
```

A script friss, egyedi nevű Compose-projektekkel és üres volume-okkal fut. Nem használja a dev vagy staging adatait. Ellenőrzi a teszteket, a teljes felhasználói utat, a szállítói hibát és helyreállítást, a külső művelet utáni workerleállást, az újralétrehozás utáni adatmegőrzést, az adatmentést és visszatöltést, a tényleges image-verzióváltást és visszaállítást. A korábban publikált forrásváltozat és az új receipt-funkció közti valódi viselkedésváltást is ellenőrzi (404 → 200 → 404 → 200). Mindkét adatbázist új volume-ra állítja vissza pending és processing feladattal, majd igazolja a teljesülést és a dupla feladás hiányát. Száz HTTP-kérés válaszidejét is megméri. Végül csak az általa létrehozott tesztprojektek erőforrásait takarítja el.

A böngészős regresszió külön fut: `npm ci --ignore-scripts`, `npx playwright install chromium`, majd `py scripts/browser_check.py`. Ehhez fejlesztői Node.js 18+ kell; az alkalmazás futtatásához továbbra sem kell Node. A CI Linuxon a böngésző rendszerfüggőségeit is telepíti. A kiadási workflow a böngészőteszteket pontosan a publikálandó image-en futtatja. Részletek: [UI-ellenőrzés](docs/UI.md#automatizált-böngészőtesztek).

A kimenet: `evidence/generated/verification.json`, teszt- és buildnaplók, alkalmazásnapló és Prometheus-metrikák. Hiba esetén nem ad sikeres eredményt; a hibát is elmenti.

```powershell
# A teljes ellenőrzésben ténylegesen tesztelt image vizsgálata
$image = (Get-Content evidence/generated/verification.json | ConvertFrom-Json).image_id
py scripts/security.py --image $image
```

A Trivy scanner rögzített digesttel fut, HIGH/CRITICAL találat esetén a parancs hibával leáll. Elkészül az image sérülékenységi jelentése, a forrás titok- és Dockerfile-konfigurációvizsgálata, valamint a CycloneDX SBOM. A scanner nem kap Docker-socketet. Az első vizsgálat letölti a sérülékenységi adatbázist.

A [helyi és távoli bizonyítékok](evidence/README.md) a repository részei. Az `evidence/local` a Windows/Docker Desktop futásokat, az `evidence/remote/ci` a GitHub Actions friss Linux-környezetének eredményeit tartalmazza. A registry-publikálás és a GitOps-telepítés külön ellenőrzendő lépés; ezek állapotát az átadási dokumentáció jelöli.

## Három alapvető felhasználói folyamat

1. **Rendelés és háttérfeldolgozás:** katalógus → rendelés → készletfoglalás + tartós feladat → szállítói nyugta → teljesített rendelés. Ellenőrzés: `maison.ops smoke` és a teljes verification script.
2. **Bizonytalan beküldés újrapróbálása:** kapcsolatvesztés után azonos idempotenciakulcs, azonos payload és rendelési token → ugyanaz a rendelés, egyszeres készletcsökkentés. A böngésző megőrzi a bizonytalan kérést az adott munkamenetben.
3. **Szállítói hiba és helyreállítás:** három sikertelen próbálkozás → `failed` állapot → okfeltárás → szállító helyreállítása → hitelesített adminisztrátori retry → ugyanaz a rendelés teljesül. Ellenőrzés: `maison.ops recovery`.

A további folyamatok az adatmentésből új környezetbe történő visszaállítás, a kétadatbázisos helyreállítás függő munkával, és a demó feladási bizonylat letöltése. A lépések, elvárt eredmények és korlátok a [folyamatleírásban](docs/FLOWS.md) és a [runbookban](docs/RUNBOOK.md) szerepelnek.

Közvetlen HTTP-használathoz lásd az [API-leírást és másolható példát](docs/API.md).

## CI, artifact és GitOps

- **CI:** pull requestre és megfelelő ágak push eseményére egységteszt, friss telepítés, integrációs/hibateszt, restore, rollback, image-vizsgálat, SBOM és Prometheus-konfigurációellenőrzés. A bizonyítékok 30 napig GitHub artifactként maradnak meg.
- **Kiadás:** `v*` Git-tag esetén a release workflow újra ellenőriz, megépíti és kipróbálja a kiadási image-et, lefuttatja a biztonsági kaput, és **ugyanazt az image-et** küldi a GHCR-be. Siker után digesttel frissíti a `deploy/staging.json` kívánt állapotát.
- **GitOps:** `scripts/reconcile.py` a Git egy konkrét commitjából olvassa a kívánt állapotot és a Compose-fájlt. Időszakosan alkalmazza és üzleti olvasási művelettel is ellenőrzi. Nem a módosított munkakönyvtárból telepít.

A dev kívánt állapota (`deploy/dev.json`) `build_from_git: true`: a vezérlő az adott Git-commit archivált forrásából épít, és futtatás előtt immutable image-ID-ra oldja fel az eredményt. A staging kívánt állapotát a már sikeresen lefutott release workflow a publikált GHCR-digestre állította. A Compose gyorsindítás továbbra is közvetlenül forrásból épít; a registryből végzett GitOps-kiadás külön is kipróbált útvonal.

```powershell
# A titok elkészítéséhez egyszer indíts staginget a fenti paranccsal.
# Helyi Git-commitból végzett egyeztetés:
py scripts/reconcile.py --environment staging --ref HEAD

# Feltöltött repository követése, 30 másodpercenként:
py scripts/reconcile.py --environment staging --ref origin/main --fetch --watch
```

A vezérlő előtérben fut; Ctrl+C leállítja. A `--watch` a felhasználó által indított helyi üzemeltetési folyamat, nem automatikusan telepített háttérszolgáltatás. Egyszerre egy vezérlő feleljen egy környezetért. Részletek: [kiadás és GitOps](docs/DELIVERY.md).

## Dokumentáció és értékelési térkép

| Értékelési terület | Maximum | Megvalósítás / bizonyíték |
| --- | ---: | --- |
| Érdemi rendszer, architektúra | 5 | [Architektúra és döntések](docs/ARCHITECTURE.md), outbox + integráció |
| Reprodukálható helyi környezet | 5 | Dockerfile, Compose, bootstrap, tiszta tesztprojekt |
| Tesztek és CI | 9 | `tests/`, `scripts/verify.py`, CI workflow, tesztnapló |
| Artifact, security, SBOM, titok | 7 | Release workflow, `scripts/security.py`, CycloneDX, kizárt generált titkok |
| Deklaratív telepítés, környezetek, rollback | 9 | Dev/staging Compose projektek, image-verzióváltás és adatmegőrzés mérése |
| CD/GitOps | 5 | Gitben tárolt kívánt állapot, pull vezérlő, digestes promotion |
| IaC és konfigurációkezelés | 5 | [Indokolt Compose/immutable-image alternatíva](docs/ARCHITECTURE.md) |
| Metrikák, naplózás, dashboard, SLO | 7 | [Megfigyelési szerződés](docs/OBSERVABILITY.md), Prometheus, Grafana |
| Megbízhatóság és recovery | 4 | Hibatűrés, lease-visszavétel, backup/restore, [runbook](docs/RUNBOOK.md) |
| AI szakmai ellenőrzése | 4 | [Elfogadott és javított javaslatok](docs/AI_REVIEW.md), ellenőrző tesztek |

A táblázat megfeleltetés, nem előre megállapított pontszám. A Kubernetes/Argo CD és OpenTofu/Ansible helyett alkalmazott alternatívák képességeit és korlátait az architektúradokumentum részletezi.

## Leállítás és megőrzés

```powershell
# A rendelési adat-volume megmarad
powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 down

# Ha monitoring is futott, annak leállítása is:
docker compose --env-file deploy/dev.env -f compose.yaml -f compose.monitoring.yaml down
```

Ne töröld a dev/staging volume-okat vagy `.secrets` fájlokat, ha az adatokat meg akarod őrizni. A titkok, mentések és helyi runtime-fájlok nem részei a beadandónak. A forrás és a kis, titokmentes bizonyítékok igen.

Beadási határidő a megadott kiírás szerint: **2026. december 13., vasárnap 23:59, magyar idő szerint**. Beadás előtt kövesd az [átadási ellenőrzőlistát](docs/SUBMISSION.md).
