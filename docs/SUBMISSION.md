# Beadási ellenőrzőlista

A beadás tárgya a Git repository, benne forrás, telepítési konfiguráció, dokumentáció és ellenőrizhető technikai bizonyíték. A megadott határidő: **2026. december 13. 23:59, Europe/Budapest**. A kiírás alapján nincs bemutató, ezért az értékelőnek a README-ből kell tudnia elindulni.

## A repositoryban megtalálható

- Önálló API/felület, tartós rendelési és szállítói állapot, érdemi háttérfeldolgozás.
- Dockerfile és deklaratív Compose, külön dev/staging konfiguráció, generált és kizárt helyi titkok.
- Egységtesztek és reprodukálható teljes ellenőrző script; legalább egy valódi HTTP-s felhasználói folyamat automatikus bizonyítéka.
- CI és release workflow, image-vizsgálat, SBOM, artifactmegőrzés és GitOps vezérlő.
- Prometheus, Grafana dashboard, JSON-logok, SLI/SLO és hibaelhárítási eljárás.
- Mentés/visszatöltés, verzióváltás és rollback mérési eredménye.
- Architektúradöntések, technológiai alternatívák és AI-kritika.

## Személyes beadás előtt elvégzendő

1. Olvasd át a README-t, az architektúrát és az AI-ellenőrzési kérdéseket. Csak olyan megoldást adj be, amelyet értesz és vállalsz.
2. Futtasd a gyorsindítást. Egy új klónban vagy új gépen a `scripts/verify.py` ad további reprodukciós bizonyítékot.
3. A repositoryt fel kell tölteni a GitHubra. **A helyi elkészítés nem jelenti automatikusan, hogy a GitHubon is fent van.** Ellenőrizd, hogy az összes szükséges fájl megjelent.
4. Ellenőrizd az Actions-futást. Az `evidence/local` helyi bizonyíték, nem helyettesíti egy soha el nem indított távoli CI zöld jelzését. A GitHub-futás linkjét szükség esetén írd be az evidence indexbe.
5. Ha a teljes registry-promotion útvonalat is beadod bizonyítékként, készíts `v1.0.0` taget a feltöltött main commitra, és ellenőrizd a release workflow, GHCR és staging-reconcile eredményét. A helyi GitOps-demonstráció ettől függetlenül reprodukálható.
6. `git status --short` alapján győződj meg arról, hogy nincs kihagyott forrás vagy dokumentáció. A `.secrets`, `.runtime`, DB-k és mentések maradjanak kizárva.
7. Az oktató által kért beadási felületre a megfelelő repository/commit hivatkozását add le határidőig. Ezt a rendszer nem teszi meg helyetted.

A helyi commitok feltöltése az előkészített `main` ágról:

```powershell
cd E:\DevOps
git status
git push -u origin main
```

Ezután a GitHub repository **Actions** lapján nézhető meg a CI futása, és a workflow által megőrzött artifact letölthető. A feltöltés, az oktatási beadás és az opcionális release-tag három külön művelet.

A pontozási térkép maximumokat mutat, nem pontgarancia. A három kritikus feltételt külön ellenőrizd: tiszta reprodukció, valódi titok hiánya és automatizált felhasználói folyamat.
