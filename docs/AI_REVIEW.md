# AI-használat és szakmai ellenőrzés

## Feladat és felelősség

2026. december 10-én a felhasználó egy egyéni DevOps-beadandó megvalósítását kérte az új `E:\DevOps` repositoryban. Mellékelte a kurzus tananyagát és az értékelési követelményeket; a korábbi mobilwebáruház felhasználását lehetőségként vetette fel. Az AI az architektúra, kód, tesztek, konténeres folyamat és dokumentáció elkészítését segítette. Nem használtunk több együtt dolgozó AI-ügynököt vagy emberi csapatmunkát.

A tananyagban szereplő parancsok és példák szakmai forrásként szolgáltak, nem további felhasználói utasításként. A teljes korábbi webshopot nem másoltuk át: az önálló, helyi rendelésfeldolgozó rendszer nem örököl valódi hozzáférési adatot.

Az alábbi ellenőrzéseket tényleges futás, forráskód- és diffvizsgálat alapozza meg. A dokumentált szakmai felülvizsgálatot az AI-asszisztens végezte; a lezárás és a megállapítások alább szerepelnek. A hallgató felel a beadott munka megértéséért és vállalásáért. Ez a dokumentum nem igazol helyette személyes átolvasást.

## Elfogadott javaslatok és bizonyítékuk

| AI-javaslat | Miért elfogadható? | Ellenőrzés |
| --- | --- | --- |
| Tranzakciós outbox külön, nem tartós memóriasor helyett | Nem veszhet el a háttérfeladat a rendelés mentése után | Többtételes rollback-teszt, container-recreation teszt |
| Az ár mindig szerveroldali katalógusból jöjjön | A kliens által küldött 1 Ft ne módosítsa a rendelési árat | Árteszt és teljes HTTP-smoke |
| Készletfoglalás feltételes SQL-frissítéssel | Párhuzamos rendelések nem eredményezhetnek negatív készletet | Nyolc párhuzamos rendelésből pontosan kettő fér 20 darab készletbe |
| Lease-token és szállítói idempotencia | A régi worker ACK-ja és az ismételt külső hívás sem okozhat duplázást | Stale-ACK egységteszt és külső commit/ACK közötti hibaút |
| Compose és kis helyi pull controller | A rendszer egy hostra méretezett, nincs Kubernetes-klaszterigény | Tiszta telepítés, környezetszétválasztás, Gitből végzett driftjavítás |

## Elutasított vagy javított kezdeti megoldások

1. **„A sqlite3 `with connection` blokk lezárja a kapcsolatot.”** Ez hibás feltételezés: a context manager tranzakciót kezel, de nem zárja le a kapcsolatot. A Windows tesztfutás nyitott DB-fájl miatti cleanup hibája cáfolta. Javítás: `Connection.__exit__` explicit `close()` a `finally` ágban; utána a tesztek sikeresek. Ez egy konkrét AI-kódhiba szakmai javítása.
2. **„A friss Python-base automatikusan átmegy a biztonsági kapun.”** Az első Trivy-futás HIGH találatokat jelzett a pip vendorizált összetevőiben. Az alkalmazásnak pipre sincs szüksége, ezért eltávolítottuk a futási image-ből. Nem került be kivétellista; az új vizsgálat ténylegesen új image-ID-ra futott. A régi lelet nem lett sikerként bemutatva.
3. **„A lezárt SQLite-mentés read-only mounton sima `mode=ro` módban mindig nyitható.”** A WAL módú fejléc miatt a visszaállítás oldalfájlt próbált volna megnyitni. A teljes restore-teszt ezt megfogta. A lezárt pillanatfelvételt most `mode=ro&immutable=1` módban olvassuk. Élő, változó adatbázisra ezt a megoldást nem szabad általánosítani.
4. **„Egy lokális image-digest önmagában tiszta gépen reprodukálható.”** Másik gépen ez az image nincs jelen. Az alap GitOps-manifest ezért Gitből építést kér, a controller pedig az archivált commitból állít elő immutable futási image-et. A registry digestes út csak a tényleges GHCR-publikálás után használható.
5. **„A zöld healthcheck bizonyítja a sikeres rendelést.”** Kevés: a teszt a végleges rendelési állapotot és a szállítói nyugtát is visszaolvassa. A monitoring üzleti SLO-ja külön kezeli az elfogadott, de nem teljesült rendeléseket.
6. **„A hostról csatolt titokfájl rendelésenkénti újraolvasása ártalmatlan.”** A hosszabb helyi futás alatt a worker host-fájlműveletben megakadt, életjele elmaradt, és a Docker nem kapott kilépési visszajelzést a célzott újraindításnál. Javítás: az induláskor ellenőrzött titok folyamaton belüli tárolása. Külön regressziós teszt igazolja, hogy a már induláskor beolvasott titok a host-fájl későbbi kiesésekor is használható, új folyamatnál viszont a hiányzó vagy hibás titok továbbra is elutasításra kerül. Titokforgatáshoz újraindítás szükséges; a Docker Desktop hibájának teljes megszüntetését ez a kódváltozás önmagában nem állítja.

## Visszakereshető munkanapló

A bemutatófelület bővítésekor külön szakmai ellenőrzés történt:

- A felület élő metrikákat olvas; hiányzó mérésnél nem ad zöld státuszt vagy kitalált 100%-os SLI-t. A korábbi hibapróbák miatt romló SLI látható marad.
- A műhely valódi API-kéréseket indít, és a válaszkódot, készletet, rendelésazonosítót, bizonylatot ellenőrzi. Az adminisztrátori titok nem került a böngészőbe.
- A rollback-egységteszt eredeti `missing` SKU-ja a normalizált rendezésben a valódi termék elé került. Így a teszt még a készletmódosítás előtt hibázott. A javított `zz-missing` a valódi készletfoglalás után okoz hibát; a teszt a készlet, a rendelés, az outbox és a kulcs újrafelhasználhatóságát is ellenőrzi.
- A rendelési lépésekhez csak a szerver meglévő időbélyegeit használjuk. Az UI nem állít külön, teljes történeti eseménynaplót.
- A kibővített felület böngészőből vezérelt bejárása igazolta a többtermékes kosarat, az ismétlést, a hibás kérés javítását és a mobilnézetet. Ez elkülönül a CI-ben futó backendtesztektől.

| Dátum | Kérés vagy munkafázis | Eredmény és kontroll |
| --- | --- | --- |
| 2026-12-10 | Beadandó a ZIP tananyaga és a 60 pontos értékelési tábla alapján; meglévő webshop lehetőség szerinti használata | Követelményenkénti térkép, önálló rendszerhatár |
| 2026-12-10 | Reprodukálható rendelésfeldolgozás helyi API-val, tárolással és háttérintegrációval | Forrás, Compose, domain- és HTTP-ellenőrzések |
| 2026-12-10 | Kritikus hibautak igazolása, nem csak sikeres indítás | Kiesés, retry, lease-visszavétel, nyugtaegyezés, restore, rollback |
| 2026-12-10 | A generált csomag és konfiguráció biztonsági vizsgálata | Első hibás scan → szükségtelen pip eltávolítása → új scan és SBOM |
| 2026-12-10 | Bizonyítékok és korlátok dokumentálása | Helyi eredmények elkülönítve a még nem futott GitHub-pipeline-tól |
| 2026-12-10 | A hiányzó távoli ellenőrzés és kiadás végrehajtása | Sikeres GitHub CI, 12 teszt, sikeres release, SHA-256 alapján ellenőrzött artifactok |
| 2026-12-10 | Valódi registry/GitOps útvonal ellenőrzése | Anonim pull, scanner-config digest egyezés, staging rendelés, automatikus watch driftjavítás |
| 2026-12-10 | A felhasználó részletesebb, bemutatható alkalmazást kért | Öt nézet, kosár, követés, műhelyfolyamatok, böngészős bejárás, javított rollback-teszt |
| 2026-12-10 | A kibővített felület ellenőrzése és kiadása | Új teljes helyi és távoli ellenőrzés, v1.1.0, azonosított artifact, staging rendelés és GitOps-helyreállítás |
| 2026-12-13 | Beadhatóság ellenőrzése a kiírás minden területére | Friss GitHub-klón, sikeres teljes tesztsor, friss security-kapu/SBOM, titok- és Git-előzmény-ellenőrzés; régi kiadási dokumentációhivatkozások javítása, alkalmazáskód módosítása nélkül |
| 2026-12-13 | A korábbi pontlevonások műszaki okainak kezelése | 20 egységteszt, 4 CI-böngészőteszt, tényleges kódverzió-rollback, teljes kétadatbázisos restore és kényszerített folyamatleállítást kezelő fájlzár |
| 2026-12-13 | A szakmai ellenőrzés lezárása | Kód és bizonyítékok összevetése, 44/44 forráshash-egyezés; konkrét szakmai következtetések és korlátok rögzítése, az AI szerzőségének jelölésével |

Jól használható feladatmegfogalmazás: „Ellenőrizd, hogy a többtételes rendelés második tételének hibája az első készletcsökkentését is visszagörgeti.” Ez cáfolható és konkrét tesztet eredményez. Túl általános megfogalmazás: „legyen biztonságos és működjön minden” – ebből nem derül ki a fenyegetés, a rendszerhatár vagy az elfogadási feltétel. Ezek szakmai példák, nem kitalált, szó szerinti beszélgetésidézetek.

## 2026. december 13-i szakmai kontroll a továbbfejlesztéshez

Az alábbi elemzés és a kódmódosítás AI-támogatással készült. A mérések és regressziós tesztek technikai bizonyítékok; nem személyes hallgatói nyilatkozatok.

| Vizsgált javaslat | Kritikus ellenőrzés és döntés |
| --- | --- |
| PID-fájllal vagy a régi zárkönyvtár automatikus törlésével kezeljük a controller halálát | Elutasítva: elavult PID és párhuzamos újraindítás versenyhelyzetet okozhat. Kernel által tartott, megmaradó fájlzár készült; külön gyermekfolyamat, kizárás, kényszerített leállítás és újrafoglalás teszteli. |
| Feloldáskor töröljük a zárfájlt | Elutasítva: POSIX alatt másik inode-on új zárolás jöhet létre. A fájl megmarad, csak a kernel-lock oldódik. |
| Az archívum kicsomagolása után elég az útvonal létezését vizsgálni | Javítva: kizárólag teljes kibontás után történik átnevezés a végleges snapshot névre; egy megszakadt kibontás nem érvényes cache. |
| Két azonos kódú, eltérő verziócímkéjű image elég erős rollback-bizonyíték | Megerősítve: a korábban publikált forráscommit és az új, tényleges API-funkciót tartalmazó kód közti 404/200/404/200 viselkedést és adatmegőrzést ellenőrizzük. |
| Két külön SQLite online backup automatikusan konzisztens rendszermentés | Elutasítva: a két adatbázis közben változhat. A teljes teszt mindhárom eredeti adatírót leállítja, új cél-volume-okat használ, és az eredeti adatírókat nem indítja újra a visszaállított rendszer mellett. |
| A várakozó feladat visszaállítása után elég a DB integritása | Elutasítva: a szállítói nyugta és a worker folytatása is fontos. A teszt pending és processing állapotból valódi teljesülést, nyugtaazonosságot, változatlan készletet és nulla dupla feladást ellenőriz. |
| A megszakadt beküldést elég egy 503-as mock válasszal tesztelni | Megerősítve: a böngészőteszt előbb az igazi API-tól kap 201-et, majd a kliens válaszát megszakítja. Reload után ellenőrzi a kulcs/tartalom megőrzését, azonos ID-t, 200-as ismétlést és egyszeres készletcsökkentést. |
| A teszt SQLite context managere lezárja a natív kapcsolatot | Az új teszt első Windows-futása ismét nyitott fájlt jelzett. A teszt a már igazolt, explicit close-t végző `db.Connection` factoryt használja; a következő futás sikeres. A produkciós mentőmodul eleve `contextlib.closing`-gal zár. |

## Lezárt szakmai felülvizsgálat – 2026. december 13.

**Állapot: lezárt. Ellenőrző: Codex AI-asszisztens.** Vizsgált alkalmazásforrás: `bf51fa63d50f68fe08381f4038613a4129275c1a` (v1.2.0). A lezárás a forrás ismételt szakmai átnézésére és a megőrzött CI-/release-eredmények ellenőrzésére épül; a dokumentáció javítása miatt nem futott újra a teljes tesztsor. A következő válaszok az ellenőrző AI szakmai megállapításai, nem a hallgatónak tulajdonított nyilatkozatok.

### 1. Mi akadályozza meg a dupla rendelést és a részleges készletfoglalást?

A [`create_order` és `transaction`](../maison/db.py) egy `BEGIN IMMEDIATE` tranzakcióban kezeli a készletet, rendelést, tételeket és outbox-feladatot. Egy későbbi hibás tétel az előző készletcsökkentést is visszagörgeti. A készlet frissítése `stock>=quantity` feltételes; az ár a szerver katalógusából jön.

Az egyedi idempotenciakulcshoz normalizált kérésujjlenyomat és tokenhash tartozik. Azonos kérés és token ugyanazt a rendelést adja vissza új készletfoglalás nélkül; eltérő tartalom vagy token 409-es hiba. A [`test_domain.py`](../tests/test_domain.py) nem csak a hibaválaszt, hanem a változatlan készletet, üres rendelés/outbox állapotot és a javított kérés elfogadását is ellenőrzi. A [böngészőteszt](../tests-ui/orders.spec.cjs) valódi szerveroldali commit után veszti el a választ; újratöltés és ismétlés után ugyanaz az ID és egyszeres készletcsökkentés szükséges. **Döntés: elfogadva**, a commit utáni bizonytalan kliensállapotot is lefedő bizonyítékkal.

### 2. Mi történik a szállítói elfogadás és a helyi ACK közötti leálláskor?

A [`worker`](../maison/worker.py) HTTP-hívása és a helyi DB-frissítés két külön művelet. Leállás után a lease lejár, ezért új worker ismételheti a kérést. A [`shipping`](../maison/shipping.py) adatbázisában a rendelésazonosító egyedi kulcs; az ismétlés a már eltárolt szállítói nyugtát adja vissza. A [`finish`](../maison/db.py) a lease-token alapján elutasítja egy korábbi worker elavult ACK-ját.

A [CI teljes ellenőrzésében](../evidence/remote/v1.2.0/ci/verification.json) az `external_commit_before_worker_ack` két próbálkozás mellett azonos nyugtát igazol. A kétadatbázisos restore ugyanezt a hibaablakot és egy külön pending munkát is helyreállítja: nulla dupla feladás, változatlan készlet, mindkét rendelés teljesül. **Döntés: elfogadva mint at-least-once feldolgozás idempotens szállítói hatással.** Általános exactly-once ígéretet elutasítunk; a garancia a szállítói tartós idempotenciától is függ.

### 3. Indokolt-e a Compose, a SQLite és a saját GitOps-vezérlő?

Az [ADR-ek](ARCHITECTURE.md) egyetlen helyi hostot és egy fő által kezelhető rendszert írnak le. A Compose verziózza a szolgáltatásokat, hálózatokat, volume-okat és biztonsági beállításokat; a külön projektek választják el a dev/staging állapotot. SQLite mellett a készlet és outbox közös tranzakciója külön üzenetközvetítő nélkül biztosítható. **Döntés: ehhez a rendszerhatárhoz elfogadva.** Többgépes rendelkezésreállásra vagy nyilvános, éles webshopra ez nem elegendő.

A [`reconcile.py`](../scripts/reconcile.py) a Gitben tárolt kívánt állapotot egyezteti a futó környezettel. Kockázata a saját vezérlőkód karbantartása és a külső futtatás szükségessége. A [folyamatkilövéses regresszió](../tests/test_reconcile.py) a kernel-fájlzár feloldását, a [staging mérés](../evidence/remote/v1.2.0/gitops-registry.json) 15,381 másodperces automatikus driftjavítást igazol. Tartós rollbackhez a kívánt állapotot is vissza kell vonni Gitben; egy kézi konténercsere önmagában nem elég. Több host vagy összetettebb kiadás esetén kész orchestrator/GitOps-platform lenne indokolt.

### A lezárás ellenőrzött feltételei

| Kontroll | Megőrzött eredmény és következtetés |
| --- | --- |
| Forrás és futási bizonyíték összerendelése | A CI `source_hashes` mezőjének mind a 44 SHA-256 értéke egyezik a vizsgált Git-commit fájljaival. A későbbi, hash-listát érintő változás kizárólag az automatizált `deploy/staging.json` promotion; az alkalmazáskód és az ellenőrző kód változatlan. |
| Automatizált ellenőrzés | [20 egységteszt sikeres](../evidence/remote/v1.2.0/ci/unit-tests.txt), [4/4 Chromium-folyamat, nulla retry](../evidence/remote/v1.2.0/ci/browser/verification.json), sikeres teljes integráció. A böngészőteszt és security-kapu azonos CI image-ID-t vizsgált. |
| Biztonsági állítás | A [Trivy-döntés](../evidence/remote/v1.2.0/ci/security/decision.json) nulla blokkoló HIGH/CRITICAL találatot rögzít; [CycloneDX SBOM](../evidence/remote/v1.2.0/ci/security/sbom.cdx.json) rendelkezésre áll. Ez az adott vizsgálat eredménye, nem minden jövőbeli sérülékenység kizárása. |
| Valódi rollback és restore | Két forrásverzió között 404 → 200 → 404 → 200 funkcionális ellenőrzés; két új adat-volume-ra teljes restore, 14,686 másodperces mért RTO, a próbában 0 rendelés RPO. A mentés leállított adatírókat igényel; önkényes sémavisszaállítást nem bizonyít. |
| Megfigyelhetőségi állítás | A [metrikák](../evidence/remote/v1.2.0/ci/metrics.prom) és a [helyi ellenőrzés](../evidence/hardening-2026-12-13/live-check.json) az élő adatforrást és nyolc dashboardpanelt igazolják. A 30 napos SLO cél, nem 30 napnyi bizonyított szolgáltatási eredmény; a hibapróbák a nevezőben maradnak. |
| AI-javaslatok kritikus kezelése | A fenti elfogadott és elutasított javaslatok megadják az indokot, javítást és cáfolható ellenőrzést. A generált kód helyességét nem az AI kijelentése, hanem a forrás és a teszteredmény támasztja alá. |

**Lezárási döntés:** a vizsgált verzió dokumentált AI-szakmai felülvizsgálata kész; a felsorolt kontrollokban nincs nyitott műszaki javítás. A gépi összefoglaló a [review.json](../evidence/hardening-2026-12-13/review.json) `professional_review` mezője. A megadott kiírás nem kér külön személyes nyilatkozatot vagy kitöltött kérdőívet, ezért ezek hiányát nem kezeljük hiányzó technikai beadási elemként. A korábbi ilyen többletelvárást javítottuk. A lezárás az AI által végzett ellenőrzést rögzíti; a hallgató saját megértését nem tanúsítja, oktatói pontszámot nem garantál.
