# Beadhatósági és továbbfejlesztési ellenőrzés – v1.2.0

Az alkalmazás és az ellenőrző folyamat műszakilag beadható. A három kötelező minimum teljesül. A korábbi pontlevonások négy műszaki okát a `bf51fa63d50f68fe08381f4038613a4129275c1a` forrásváltozat kezeli, valódi futási bizonyítékokkal. Ez nem oktatói pontozás és nem garantált 60 pont.

A személyes hallgatói szakmai ellenőrzéshez visszajelzést kértünk; ilyen válasz nélkül nem állítjuk azt, hogy a hallgató saját átolvasása már megtörtént. A technikai kontrollokat és a személyes nyilatkozatot az [AI-dokumentáció](AI_REVIEW.md) külön kezeli.

## Kötelező minimumok

| Minimum | Bizonyíték |
| --- | --- |
| Tiszta reprodukció | A [CI](https://github.com/wia09/DevOps/actions/runs/49122270988) új Linux-runneren, friss checkoutból, külön Compose-projektekkel és üres volume-okkal futott. [Teljes eredmény](../evidence/remote/v1.2.0/ci/verification.json). |
| Valódi titok nem kerül a beadásba | Generált és Gitből kizárt admin secret; rendelési tokenek hash-elve tárolva. Az aktuális CI forrás- és image-vizsgálata sikeres. A korábbi teljes verziózottfájl-/Git-előzmény-ellenőrzés is megmarad az [auditban](../evidence/audit-2026-12-13/history-review.json). Mintafelismerő vizsgálat nem bizonyít minden lehetséges titokformátum felismerését. |
| Automatizált felhasználói folyamat | Valódi API-alapú rendelés és négy Chromium-folyamat: kosár és letöltés, commit utáni kapcsolatvesztés/reload/retry, hibás kérés javítása, mobilnézet. [Böngészős eredmény](../evidence/remote/v1.2.0/ci/browser/verification.json). |

## A korábbi levonások kezelése

| Korábbi hiány | Megvalósítás és cáfolható ellenőrzés |
| --- | --- |
| Nincs CI-böngészőteszt | Négy Playwright/Chromium-teszt, nulla automatikus retry. A megszakítás az igazi API 201-es válasza után történik, majd reload után 200, ugyanaz az ID és egyszeres készletcsökkentés szükséges. A bizonylat ténylegesen letöltődik és a JSON-t a teszt beolvassa. |
| A rollback csak verziójelölésében eltérő kódot vizsgál | A publikált v1.1.0 commitjából épített baseline és az új receipt API-t tartalmazó kód váltakozik. Ugyanazon rendelésen a funkció válaszai 404 → 200 → 404 → 200; az üzleti snapshot változatlan. |
| A controller halála beragadt könyvtárzárat hagyhat | Kernel-fájlzár, amelyet a folyamat megszűnése old. A regressziós teszt valódi gyermekfolyamatot kényszerít leállásra, és ugyanazon fájl mellett sikeresen újrafoglalja a zárat. Közben egy másik vezérlő kizárt. Atomikus Git-checkout-cache és parancsidőkorlát is készült. |
| A restore nem igazol két adattárat és függő munkát | API/worker/shipping leállítás után mindkét DB új volume-ra töltődik vissza. A pending és processing feladatok teljesülnek; a külső ACK előtti hibaablakból ugyanaz a nyugta tér vissza. A készlet változatlan, dupla feladás nincs. |
| A hallgató saját ellenőrzése nincs igazolva | Az AI szakmai döntési naplója kibővült konkrét elutasított javaslatokkal és regressziós eredményekkel. A személyes visszajelzés külön bekért adat; azt az AI nem írja meg megtörténtként a hallgató helyett. |

A négy műszaki javítás összefoglalója: [review.json](../evidence/hardening-2026-12-13/review.json).

## A tíz értékelési terület

| Terület | Maximum | Konkrét megvalósítás |
| --- | ---: | --- |
| Érdemi rendszer, architektúra | 5 | Tranzakciós készletfoglalás, outbox, lease-es worker, tartós szállítói idempotencia; [ADR-ek](ARCHITECTURE.md). |
| Reprodukálhatóság és repository | 5 | Digestes Dockerfile, deklaratív Compose, bootstrap, dokumentált előfeltételek, friss CI-környezet. |
| Tesztek és CI | 9 | 20 egységteszt, teljes HTTP- és helyreállítási ellenőrzés, 4 böngészőteszt; [tesztnapló](../evidence/remote/v1.2.0/ci/unit-tests.txt). |
| Artifact, security, SBOM, titkok | 7 | Kiadási kapuk, azonosított image, CycloneDX, kizárt generált titkok; [security-döntés](../evidence/remote/v1.2.0/ci/security/decision.json). |
| Telepítés, környezetek, rollback | 9 | Külön dev/staging állapot, két valódi kódverzió közti funkcionális visszaállítás, adatmegőrzéssel. |
| CD/GitOps | 5 | Gitben tárolt digest, automatizált promotion, pull/watch controller, kernel-zár és megszakítási regresszió. |
| IaC és konfigurációkezelés | 5 | Compose/Dockerfile/Git/bootstrap felelősségek és indokolt alternatívák, környezeti izoláció. |
| Megfigyelhetőség | 7 | Prometheus, JSON-logok, provisionált Grafana, riasztások, HTTP és üzleti SLO; [mérési leírás](OBSERVABILITY.md). |
| Megbízhatóság és helyreállítás | 4 | Hiba/retry, lease-visszavétel, adatmegőrzés, teljes kétadatbázisos restore; [runbook](RUNBOOK.md). |
| AI szakmai ellenőrzése | 4 | Konkrét elfogadott és elutasított javaslatok, javított hibák, futó regressziós kontrollok; személyes hallgatói visszajelzés elkülönítve. |

Az alternatív eszközök értékelését a rendszerigények és az igazolt képességek alapozzák meg. Nem állítunk többgépes rendelkezésreállást, 30 napos bizonyított SLO-tartást, nyilvános webshopbiztonságot vagy tetszőleges sémák közti adatrollbacket. A teljes mentés leállított adatírókat igényel. A fejlesztői Node/Playwright-függőség nincs az alkalmazásimage-ben.

A korábbi, 12 tesztes és csak lezárt rendelési feladatokra vonatkozó jegyzőkönyv történeti változatként [itt](READINESS-v1.1.0.md) marad meg. A formális beadás és a megoldás személyes megértése továbbra is a hallgató feladata.
