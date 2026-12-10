# Technikai bizonyítékok

Az `evidence/local` fájljai 2026. december 10-i, tényleges helyi futások eredményei. Új futás friss adatokat adhat. Nem kézzel kitöltött tesztvázak.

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

A `verification.json` a forrásfájlok SHA-256 értékeit is menti. Később módosult dokumentáció nem változtatja meg egy korábbi futás tényét; alkalmazás-/teszt-/telepítési módosítás után új futás kell. A security döntés pontosan a benne megadott image-re vonatkozik. Minden folyamat kilépési kódját ellenőrizni kell.

A végső `security/decision.json` image-ID-ja a `clean-clone-verification.json` tesztelt image-ID-jával egyezik. A klón a `88273460f832470aca4741be452f9f60998f2006` forráscommitból készült; a későbbi kiegészítések dokumentációt, bizonyítékokat és a Linux bootstrap titokfájljának jogosultságát érintik. A bootstrap módosítása `sh -n` szintaxisellenőrzést kapott. Az alkalmazáskód a klónban teljes körűen ellenőrzött változat.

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

A GitHub Actions és GHCR-képességet workflow-fájlok írják le. **Távoli futási link csak tényleges feltöltés és sikeres futás után áll rendelkezésre.** Helyi eredményt nem állítunk távoli pipeline-bizonyítéknak. A forrásból működő helyi GitOps-útvonalat ettől külön vizsgáljuk.
