# Történeti ellenőrzés: v1.1.0

Ez a korábbi állapot jegyzőkönyve. Az aktuális eredmény: [READINESS.md](READINESS.md). Az alábbi számok és restore-korlátok a v1.1.0 változatra vonatkoznak.

# Beadhatósági ellenőrzés – 2026. december 13.

**Eredmény: a repository műszakilag beadható a megadott kiírás alapján.** Beadást blokkoló műszaki hiányt az ellenőrzés nem talált. Ez megfelelőségi értékelés, nem oktatói pontozás és nem garantált 60 pont.

Az ellenőrzött repository a `https://github.com/wia09/DevOps.git` címről új könyvtárba klónozott `0bfab00a000c27e6afbc69846da4ddc788e8f7c9` commit. A teljes tesztsor új Compose-projektekkel és üres adat-volume-okkal futott. Az eredeti dev/staging adatokat nem használta. Az alkalmazáskódon nem kellett változtatni; a kiadási dokumentáció régi verzióhivatkozásait javítottuk, és az új bizonyítékokat elmentettük.

## A három kötelező minimum

| Minimum | Eredmény és bizonyíték |
| --- | --- |
| Tiszta környezetben reprodukálható | **Teljesül:** friss GitHub-klón, új konténerek és új volume-ok; a [teljes ellenőrzés](../evidence/audit-2026-12-13/verification.json) PASS. A Docker és a script futtatásához szükséges Python dokumentált előfeltétel. |
| Nincs valódi hozzáférési titok a beadásban | **Az ellenőrzések nem találtak titkot:** a generált titok és a DB Gitből kizárt; a [verziózott fájlok Trivy-vizsgálata](../evidence/audit-2026-12-13/security/all-tracked-secrets.json) nulla titoktalálatot adott, a [Git-előzmény ellenőrzése](../evidence/audit-2026-12-13/history-review.json) sem jelzett ismert kulcsformátumot vagy privát kulcsot. Egy mintafelismerő vizsgálat nem bizonyít minden lehetséges titokformátum felismerését. |
| Legalább egy automatizált felhasználói folyamat | **Teljesül:** a katalógus → rendelés → háttérfeldolgozás → szállítói bizonylat teljes HTTP-út működött, idempotencia- és jogosultságellenőrzéssel. A `verification.json` `user_flow` eredménye PASS. |

## Értékelési területenkénti megfeleltetés

| Terület | Kiírás szerinti maximum | Megtalálható megvalósítás és bizonyíték |
| --- | ---: | --- |
| Érdemi rendszer és architektúra | 5 | Felület és API, tranzakciós SQLite-készletfoglalás, tartós outbox, lease-es worker és külön állapottal működő szállítási integráció. Nem csupán CRUD. [Architektúra és döntések](ARCHITECTURE.md). |
| Helyi reprodukció és repository | 5 | Digesttel rögzített Dockerfile, Compose, bootstrap, áttekinthető könyvtárak, README. Az új klón teljes tesztje sikeres. |
| Tesztek és CI | 9 | [12 sikeres egységteszt](../evidence/audit-2026-12-13/unit-tests.txt), HTTP-integráció, hibautak, restore, rollback; [sikeres GitHub CI](https://github.com/wia09/DevOps/actions/runs/48649533780). |
| Artifact, security, SBOM, titokkezelés | 7 | [v1.1.0 kiadás](https://github.com/wia09/DevOps/releases/tag/v1.1.0), GHCR-digest, SBOM, generált secret-file. A frissen tesztelt image-re futó [új biztonsági kapu](../evidence/audit-2026-12-13/security/decision.json) PASS, HIGH/CRITICAL blokkoló találat nélkül; [friss SBOM](../evidence/audit-2026-12-13/security/sbom.cdx.json). |
| Telepítés, környezetek, verzióváltás, rollback | 9 | Deklaratív Compose, külön dev/staging projektek és állapot; valódi két-image-es verzióváltás és visszaállítás, adatmegőrzéssel. |
| CD/GitOps | 5 | Gitben tárolt kívánt állapot, tagre induló automatizált release/promotion, helyi pull controller és watch mód. [Sikeres kiadás](https://github.com/wia09/DevOps/actions/runs/48650284858), [v1.1.0 driftjavítási bizonyíték](../evidence/remote/v1.1.0/gitops-registry.json). |
| IaC és konfigurációkezelési döntések | 5 | Compose kezeli a konténeres infrastruktúrát, Dockerfile a futási környezetet, Git a konfigurációt. A Kubernetes/Argo CD és OpenTofu/Ansible alternatíváinak képességei és korlátai az ADR-ekben szerepelnek. |
| Metrikák, naplózás, dashboard, SLI/SLO | 7 | Prometheus-metrikák, JSON-logok, provisionált nyolcpaneles Grafana, riasztások és meghatározott SLO-k. [Mérési leírás](OBSERVABILITY.md), [korábbi élő monitoringpróba](../evidence/local/observability.json). |
| Megbízhatóság és helyreállítás | 4 | Frissen lefutott szállítói kiesés/retry, lease-visszavétel, adatmegőrzés, backup/restore és rollback; [kipróbált runbook](RUNBOOK.md). |
| AI-munkafolyamat szakmai ellenőrzése | 4 | [AI-dokumentáció](AI_REVIEW.md): elfogadott és elutasított/javított javaslatok, konkrét hibák, futási bizonyítékok és személyes ellenőrzési kérdések. A hallgató saját átolvasását nem állítja megtörténtnek. |

Öt felhasználói/helyreállítási folyamat dokumentált a [FLOWS.md](FLOWS.md) fájlban; közöttük szállítói kiesés és adat-visszaállítás is szerepel. A forrás, telepítési konfiguráció, működési és reprodukciós README, architektúra, teszteredmények, megfigyelhetőségi eredmények, runbook és AI-leírás a repository része.

## A friss futás eredménye és korlátai

- 12/12 egységteszt; a teljes elkülönített ellenőrzés minden lépése PASS.
- Új adatbázisba visszatöltés: az üzleti snapshot egyezik, integritás `ok`, mért RTO 13,176 másodperc. A restore kész rendelési feladatokra vonatkozik; a külön szállítói adatbázis teljes katasztrófavédelmét nem bizonyítja.
- Száz helyi, szekvenciális HTTP-kérés: nulla hiba, mért P95 21,074 ms. Ez kis mintás helyi mérés, nem termelési kapacitásbecslés.
- A tesztelt image és a frissen vizsgált image azonos. A biztonsági kapu nulla HIGH/CRITICAL blokkoló találatot adott; ez nem a teljes gazdagép és az összes opcionális monitoringimage auditja.
- A korábbi UI-, monitoring- és GitOps-kísérletek bizonyítékait és a hozzájuk tartozó változatlan kódot ellenőriztük; ezeket az élő kísérleteket most nem ismételtük meg.
- A GitHubon ellenőrzött alkalmazás forrása `934c631…`; a friss klónban az alkalmazás, tesztek, workflow-k és üzemeltetési scriptek ehhez képest változatlanok. A későbbi commitok dokumentációt, bizonyítékokat és az ellenőrzött staging digestet tartalmazzák.

A helyi SLO-cél elmaradása a dokumentált hibapróbák miatt nem azonos a hiányzó megfigyelhetőséggel. A projekt nem állít 30 napos bizonyított SLO-tartást, többgépes rendelkezésreállást vagy nyilvános, termelési webshopüzemet. A megadott kiírás helyi, egy főre méretezett rendszeréhez ezek nem előírt képességek. Az alternatív technológiai döntések pontozásáról az oktató dönt.

## Ami a hallgatónál marad

Beadás előtt olvasd át a megoldást és az [AI-ellenőrzési kérdéseket](AI_REVIEW.md#hallgatói-ellenőrzés-beadás-előtt). Csak a ténylegesen megértett és ellenőrzött megoldást vállald saját egyéni projektként. Ezt az audit nem tudja helyetted igazolni. A beadási felületre a repository hivatkozását és az oktató által esetleg kért konkrét commitot add le; a technikai elkészítés nem helyettesíti a formális beadást.

A gépi összefoglaló: [review.json](../evidence/audit-2026-12-13/review.json).
