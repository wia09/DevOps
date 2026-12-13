# Technikai bizonyítékok

Az aktuális **v1.2.0** bizonyítékai az [evidence/remote/v1.2.0](remote/v1.2.0/ci-run.json) és [hardening-2026-12-13](hardening-2026-12-13/review.json) alatt vannak. A CI 20 egységtesztet és 4 Chromium-tesztet futtatott, nulla retry-val. A teljes restore mindkét adatbázist, pending/processing munkát és a külső ACK előtti hibaablakot is lefedi. A rollback egy korábban publikált forrásváltozat és az új receipt-funkció között 404/200/404/200 eredményt igazol. A kernel-lock regresszió valódi gyermekfolyamatot kényszerít leállásra. A [kiadási futás](remote/v1.2.0/release-run.json) ugyanezeken a kapukon átment; a [registry/GitOps bizonyíték](remote/v1.2.0/gitops-registry.json) a vizsgált és publikált image azonosságát is ellenőrzi. A [lezárt AI-szakmai felülvizsgálat](../docs/AI_REVIEW.md) a kódhoz rendeli a megállapításokat; a gépi összefoglaló `professional_review` mezője 44/44 forráshash-egyezést rögzít. A szerző az AI-asszisztens; személyes hallgatói átolvasást nem állítunk.

A korábbi, **2026. december 13-i beadás előtti audit (v1.1.0)** az [audit-2026-12-13](audit-2026-12-13/review.json) könyvtárban található. Új GitHub-klón és új adat-volume-ok mellett 12 egységteszt, a teljes üzleti/helyreállítási tesztsor, azonos image-re futó friss biztonsági kapu és SBOM, a verziózott fájlok teljes titokvizsgálata, valamint Git-előzmény-ellenőrzés készült. A szöveges megfeleltetés: [beadhatósági jegyzőkönyv](../docs/READINESS.md). Az alkalmazás forrása nem változott; a részletes kiadási dokumentáció régi verzióhivatkozásait javítottuk.

Az `evidence/local` fájljai a korábbi, 2026. december 10-i tényleges helyi futások eredményei. Új futás friss adatokat adhat. Nem kézzel kitöltött tesztvázak.

A kibővített, ötnézetes felülethez új [teljes helyi ellenőrzés](local/ui-verification/verification.json), [böngészős bejárás](local/ui-review.json), képernyőképek és [távoli CI](remote/v1.1.0/ci-run.json) tartozik. A [kiszolgált fájlok hash-ellenőrzése](local/ui-build.json) igazolja, hogy a localhoston megjelenő HTML, CSS és JavaScript megegyezik a sikeres távoli CI-ben ellenőrzött forrással. A régebbi futások történeti bizonyítékként megmaradnak.

A `v1.1.0` [kiadási futása](remote/v1.1.0/release-run.json), [security-döntése](remote/v1.1.0/release/security/decision.json) és [SBOM-ja](remote/v1.1.0/release/security/sbom.cdx.json) is megmarad. A [registry/GitOps-próba](remote/v1.1.0/gitops-registry.json) ellenőrizte a publikált és vizsgált image azonosságát, a staging verzióját és a 15,863 másodperces automatikus API-helyreállítást. A [staging rendelési próba](remote/v1.1.0/staging-smoke.json) az új csomagból végzett teljes üzleti út. A [GitHub-kiadáshoz](remote/v1.1.0/github-release.json) hat külön letölthető bizonyíték tartozik.

Távoli bizonyíték: az első [GitHub CI-futás](https://github.com/wia09/DevOps/actions/runs/48640302793) sikeres. A [futás és artifact metaadatai](remote/ci-run.json), a [teljes ellenőrzés](remote/ci/verification.json), a [12 egységteszt naplója](remote/ci/unit-tests.txt), a [security-döntés](remote/ci/security/decision.json) és a [CycloneDX SBOM](remote/ci/security/sbom.cdx.json) letöltve és verziózva rendelkezésre állnak. A letöltött ZIP SHA-256 értéke egyezett a GitHub által megadott artifact-digesttel.

A [kiadási workflow](https://github.com/wia09/DevOps/actions/runs/48641058477) is sikeres. A [release-futás metaadatai](remote/release-run.json), a [kiadási security-döntés](remote/release/security/decision.json), a [kiadási SBOM](remote/release/security/sbom.cdx.json) és a [teljes kiadási napló](remote/release-job.log) szintén megmaradnak a repositoryban. A [GitHub-kiadás](remote/github-release.json) nyilvános hivatkozással rendelkezik.

A [registryből végzett GitOps-próba](remote/gitops-registry.json) igazolja az anonim image-letöltést, a vizsgált és publikált image konfigurációs digestjének egyezését, a `v1.0.0` staging-verziót, a teljesült rendelést és az automatikus watch mód driftjavítását. A konténer indulási ideje megváltozott, a szolgáltatás kézi újraindítása nélkül visszaállt, az adatbázis integritása `ok` maradt.

| Bizonyíték | Mit igazol? |
| --- | --- |
| [verification.json](local/verification.json) | Tiszta tesztprojekt, egységtesztek, valódi HTTP-rendelés, idempotencia, hibaút, lease-helyreállítás, újralétrehozás, backup/restore, image-váltás és rollback, 100 kérés |
| [unit-tests.txt](local/unit-tests.txt) | Tesztnevek, futtatott tesztek száma és eredménye Dockerben |
| [application.log](local/application.log) | Tényleges API/worker/szállítói események, titkok nélkül |
| [metrics.prom](local/metrics.prom) | A verification tesztkörnyezet metrikáinak pillanatfelvétele |
| [security/decision.json](local/security/decision.json) | A vizsgált image azonosítója, scanner digestje és HIGH/CRITICAL kapu |
| [security/vulnerabilities.json](local/security/vulnerabilities.json) | Az image sérülékenységi lelete |
| [security/sbom.cdx.json](local/security/sbom.cdx.json) | Valódi CycloneDX összetevőjegyzék |
| [security/source-scan.json](local/security/source-scan.json) | Forrástitok- és Dockerfile-konfigurációvizsgálat |
| [observability.json](local/observability.json) | Prometheus target, dashboard provisionálás, valódi firing riasztás és helyreállítás |
| [application.jpg](local/application.jpg) | Böngészőben megjelenő rendelés és feldolgozási nyugta |
| [dashboard.jpg](local/dashboard.jpg) | Valódi forgalom, válaszidő, feladatsor és az incidens üzleti SLO-hatása |
| [gitops.json](local/gitops.json) | Commitból végzett egyeztetés, idempotens ismétlés és staging driftjavítás |
| [environment-isolation.json](local/environment-isolation.json) | A dev rendelések nem jelennek meg az üres staging adatbázisban |
| [static-checks.json](local/static-checks.json) | JavaScript-szintaxis, actionlint és Prometheus-konfigurációellenőrzés |
| [clean-clone-verification.json](local/clean-clone-verification.json) | A teljes tesztsor külön, csak commitolt fájlokat tartalmazó klónból, új Docker-volume-okkal |
| [worker-recovery.json](local/worker-recovery.json) | A hosszabb helyi futás alatt megakadt worker helyreállítása, adat- és készletmegőrzéssel |
| [ui-review.json](local/ui-review.json) | Az ötnézetes felület böngészős bejárása, többtermékes kosár, valódi műhelyfolyamatok és mobilnézet |
| [ui-verification/verification.json](local/ui-verification/verification.json) | A kibővített felület forrásával megismételt teljes, elkülönített helyi ellenőrzés |
| [ui-build.json](local/ui-build.json) | A localhoston kiszolgált három frontendfájl megegyezik a távoli CI forrásával |

A `verification.json` a forrásfájlok SHA-256 értékeit is menti. Később módosult dokumentáció nem változtatja meg egy korábbi futás tényét; alkalmazás-/teszt-/telepítési módosítás után új futás kell. A security döntés pontosan a benne megadott image-re vonatkozik. Minden folyamat kilépési kódját ellenőrizni kell.

A korábbi helyi bizonyítékcsoportban a `security/decision.json` image-ID-ja a `clean-clone-verification.json` tesztelt image-ID-jával egyezik. Az akkori klón a `88273460f832470aca4741be452f9f60998f2006` forráscommitból készült; ez történeti állapot. Az új rendelési központ forrása `934c631ec6481c25f70d7a32909c274d523fcd01`: külön helyi teljes teszt és friss GitHub CI ellenőrizte. A friss CI security-döntése pontosan a saját `verification.json` fájljában szereplő image-ID-ra vonatkozik.

A kontrollált monitoringincidens az üzleti SLO-t 66,7%-ra rontotta a háromrendeléses mintában. Ezt a piros értéket megtartjuk: a riasztás és helyreállítás sikeres tesztje nem jelenti azt, hogy az SLO teljesült. A mintát nem tisztítottuk meg a hibás rendeléstől.

## Új bizonyíték előállítása

```powershell
py scripts/verify.py
$image = (Get-Content evidence/generated/verification.json | ConvertFrom-Json).image_id
py scripts/security.py --image $image
# Futtatott dev és monitoring stack mellett:
py scripts/check_monitoring.py
```

Az új generált nagyobb futási állományok alapértelmezetten Gitből kizártak. A beadáshoz kiválasztott, ellenőrzött és titokmentes kis eredmények kerülhetnek külön verziózott könyvtárba. Nyers DB, helyi backup, admin token és böngészős order-token nem kerülhet ide.

## Mit nem bizonyítanak ezek a fájlok?

Nem bizonyítanak többgépes hibatűrést, 30 napos SLO-tartást, nagy terhelésű kapacitást vagy automatikus adatbázis-downgrade-et. A helyi restore lezárt rendelési feladatokra vonatkozik; a külön szállítói rendszer teljes katasztrófavédelmi mentése nem része.

A GitHub CI már ténylegesen lefutott; az eredménye az `evidence/remote/ci` könyvtárban van. A forrásból működő helyi GitOps-útvonal és a registryből végzett kiadás külön vizsgálat. Egy sikeres CI-futás önmagában nem bizonyít sikeres publikálást vagy telepítést.
