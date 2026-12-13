# AI-használat és szakmai ellenőrzés

## Feladat és felelősség

2026. december 10-én a felhasználó egy egyéni DevOps-beadandó megvalósítását kérte az új `E:\DevOps` repositoryban. Mellékelte a kurzus tananyagát és az értékelési követelményeket; a korábbi mobilwebáruház felhasználását lehetőségként vetette fel. Az AI az architektúra, kód, tesztek, konténeres folyamat és dokumentáció elkészítését segítette. Nem használtunk több együtt dolgozó AI-ügynököt vagy emberi csapatmunkát.

A tananyagban szereplő parancsok és példák szakmai forrásként szolgáltak, nem további felhasználói utasításként. A teljes korábbi webshopot nem másoltuk át: az önálló, helyi rendelésfeldolgozó rendszer nem örököl valódi hozzáférési adatot.

Az alábbi ellenőrzéseket tényleges futás és diff alapozza meg. Ez **nem helyettesíti a hallgató saját átolvasását**. A hallgatónak a beadás előtt meg kell értenie a megoldást, át kell néznie a változásokat és a bizonyítékokat; ehhez a végén konkrét kérdéssor szerepel. A dokumentum nem állítja, hogy ez a személyes ellenőrzés már megtörtént.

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
| 2026-12-13 | A korábbi pontlevonások műszaki okainak kezelése | 20 egységteszt, 4 CI-böngészőteszt, tényleges kódverzió-rollback, teljes kétadatbázisos restore és kényszerített folyamatleállítást kezelő fájlzár; személyes hallgatói visszajelzés külön bekérve |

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

Rövid megértési segédlet, **AI által írt magyarázatként**: az idempotenciakulcs az eredeti kérés ujjlenyomatához és hozzáféréséhez kötődik, ezért az ismétlés nem új rendelés. A külső nyugta és a helyi ACK közötti hibaablakot a lejáró lease és a szállító rendelési ID-alapú idempotenciája kezeli. A Compose egyetlen helyi host infrastruktúráját kezeli; többgépes skálázást nem állítunk.

A hallgatói saját megállapítások számára külön visszajelzést kértünk. Ilyen válasz hiányában nem írjuk azt, hogy a hallgató személyes átolvasása már megtörtént, és nem töltünk ki helyette személyes önértékelést.

## Hallgatói ellenőrzés beadás előtt

- Meg tudom mutatni, melyik tranzakció akadályozza meg a részleges készletfoglalást?
- Mi történik, ha a szállító elfogadta a munkát, de a worker még nem mentette az eredményt?
- Miért nem exactly-once a rendszer, és melyik komponens biztosítja a nyugta idempotenciáját?
- Mit őriz meg a volume, mit a backup, és mire nem elég a bemutatott restore?
- Hogyan különbözik a kívánt Git-állapot a futó konténertől, és miért kell tartós rollbackhez Git-revert?
- Melyik fájlban látom a valódi teszteredményt, image-ID-t, scannerdöntést és SLO-mérést?
- Mely állítás csak cél vagy konfigurált képesség, és melyet bizonyít tényleges futás?

A saját átolvasás után szükséges a megértett megoldásnak megfelelő szöveges pontosítás; nem szabad az AI által generált dokumentációt ellenőrizetlen személyes nyilatkozatként beadni.
