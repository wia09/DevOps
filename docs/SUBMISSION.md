# Beadási ellenőrzőlista

A beadás tárgya a Git repository, benne forrás, telepítési konfiguráció, dokumentáció és ellenőrizhető technikai bizonyíték. A megadott határidő: **2026. december 13. 23:59, Europe/Budapest**. A kiírás alapján nincs bemutató, ezért az értékelőnek a README-ből kell tudnia elindulni.

A december 13-i [beadhatósági ellenőrzés](READINESS.md) friss klónból megismételte a teljes tesztsort és a biztonsági kaput. Az eredmény műszakilag beadható, a dokumentált [AI-szakmai felülvizsgálat](AI_REVIEW.md) lezárt. A saját megértés és a formális beadás továbbra is a hallgató felelőssége; külön személyes nyilatkozatot a kiírás nem követel meg.

## A repositoryban megtalálható

- Önálló API/felület, tartós rendelési és szállítói állapot, érdemi háttérfeldolgozás.
- Dockerfile és deklaratív Compose, külön dev/staging konfiguráció, generált és kizárt helyi titkok.
- Egységtesztek és reprodukálható teljes ellenőrző script; legalább egy valódi HTTP-s felhasználói folyamat automatikus bizonyítéka.
- CI és release workflow, image-vizsgálat, SBOM, artifactmegőrzés és GitOps vezérlő.
- Prometheus, Grafana dashboard, JSON-logok, SLI/SLO és hibaelhárítási eljárás.
- Mentés/visszatöltés, verzióváltás és rollback mérési eredménye.
- Architektúradöntések, technológiai alternatívák és AI-kritika.

## Igazolt műszaki állapot

| Terület | Tényleges eredmény |
| --- | --- |
| Nyilvános repository | [wia09/DevOps](https://github.com/wia09/DevOps), teljes forrás és dokumentáció |
| Távoli CI | [Sikeres Linux-futás](https://github.com/wia09/DevOps/actions/runs/49122270988): JS-szintaxis, 20 egységteszt és 4 Chromium-teszt, üzleti folyamat, hibaút, restore és rollback |
| Biztonság és SBOM | A CI-ben és a kiadáskor is sikeres HIGH/CRITICAL kapu, letöltött és hash alapján ellenőrzött artifact |
| Kiadás és promotion | [Sikeres release workflow](https://github.com/wia09/DevOps/actions/runs/49123073754), automatikus staging-manifest commit |
| Publikált artifact | [v1.2.0 kiadás](https://github.com/wia09/DevOps/releases/tag/v1.2.0), nyilvánosan letölthető GHCR-image digesttel |
| Registryből telepítés | A staging a publikált `v1.2.0` image-et futtatja, friss sikeres rendelési ellenőrzéssel |
| Automatikus GitOps-egyeztetés | A watch mód a manuálisan leállított staging API-t 15,381 másodperc alatt visszahozta, adatmegőrzéssel |
| Bemutatófelület | Öt nézet, többtermékes kosár, részletes követés, valódi API-alapú műhelyfolyamatok, asztali és mobil bejárás, képernyőképek |
| Teljes rendszer-restore | Két új volume, pending és processing munka, azonos külső nyugta, nulla dupla feladás; aktuális CI-ben ellenőrizve |
| AI szakmai ellenőrzése | Lezárt kód- és bizonyítékalapú jegyzőkönyv, 44/44 forráshash-egyezés, indokolt elfogadott/elutasított javaslatok, egyértelmű AI-szerzőség |
| Helyi helyreállítás | A Docker Desktop-hiba után a korábbi négy rendelés és a készletek megmaradtak, a függő rendelés teljesült |

A megőrzött, gépi eredmények az [evidence indexben](../evidence/README.md) találhatók. A műszaki eredmény nem jelent automatikus 60 pontos értékelést; az alternatív technológiai döntések indoklását is el kell olvasni.

## Saját áttekintés és formális beadás

1. Olvasd át a README-t, az architektúrát és a lezárt AI-szakmai felülvizsgálat megállapításait. Csak olyan megoldást adj be, amelyet értesz és vállalsz. Külön kérdőív kitöltése nem beadási követelmény.
2. Futtasd a gyorsindítást. Egy új klónban vagy új gépen a `scripts/verify.py` ad további reprodukciós bizonyítékot.
3. Nyisd meg a nyilvános repositoryt, és ellenőrizd, hogy a forrás, dokumentáció és bizonyítékok is megjelentek. A feltöltés már megtörtént.
4. Nézd át a fenti sikeres Actions-futás tesztnaplóját és artifactját. Az `evidence/local` a helyi, az `evidence/remote` a távoli futásokat őrzi.
5. A `v1.2.0` taget és kiadást már létrehoztuk; ne hozd létre újra ugyanazt a taget. További alkalmazásváltoztatás új ellenőrzést és új verziót igényel. A korábbi v1.0.0 és v1.1.0 történeti kiadásként megmarad.
6. `git status --short` alapján győződj meg arról, hogy nincs kihagyott forrás vagy dokumentáció. A `.secrets`, `.runtime`, DB-k és mentések maradjanak kizárva.
7. Az oktató által kért beadási felületre a megfelelő repository/commit hivatkozását add le határidőig. Ezt a rendszer nem teszi meg helyetted.

Későbbi, saját módosításaid feltöltése az előkészített `main` ágról:

```powershell
cd E:\DevOps
git status
git push -u origin main
```

Ezután a GitHub repository **Actions** lapján nézhető meg a CI futása, és a workflow által megőrzött artifact letölthető. A feltöltés, az oktatási beadás és az opcionális release-tag három külön művelet.

A pontozási térkép maximumokat mutat, nem pontgarancia. A három kritikus feltételt külön ellenőrizd: tiszta reprodukció, valódi titok hiánya és automatizált felhasználói folyamat.
