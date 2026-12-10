# Felhasználói és helyreállítási folyamatok

## 1. Készülék rendelése

Előfeltétel: egészséges dev stack, készleten lévő termék. A Készülékek nézetben a vásárló több terméket is kosárba tesz, típusonként 1–10 darabos mennyiséggel, majd kitalált vásárlói jelöléssel beküldi. A kliens új UUID idempotenciakulcsot és külön hozzáférési tokent készít. A szerver a saját árából számol, egyetlen tranzakcióban csökkenti a készletet és menti a rendelést/feladatot. A válasz 201 és a rendelés UUID-ja. A worker nyugtát kér, majd `fulfilled` állapotot rögzít. A Rendelések nézet 2 másodpercenként lekérdezi az állapotot az aktív böngészőlapon.

**Siker:** rendelés és szállítói azonosító visszaolvasható, készlet csak egyszer csökkent. Automatizálás: `smoke`, `test_server_owns_price_and_outbox_is_atomic`.

## 2. Bizonytalan beküldés és készlethiány

Ha a POST válasza elveszik, a felület megőrzi a payloadot és a két kulcsot `sessionStorage` alatt. Az „újrapróbálás” ugyanazt a kérést küldi. Már mentett rendelésre 200 és ugyanaz az ID jár; új készletfoglalás nincs. Ha ugyanahhoz a kulcshoz más payloadot társítanak, 409 a válasz. Ha egy tétel készlete kevés, a teljes rendelés visszagörgetődik; a korábbi tételek készlete is megmarad.

**Siker:** ismételt hívás nem duplikál; a többtételes hiba semmilyen félkész rendelést nem hagy. Automatizálás: `smoke`, `test_same_key_does_not_duplicate_or_reserve_twice`, `test_multi_item_failure_rolls_back_stock_and_outbox`, párhuzamos készletfoglalási teszt.

## 3. Szállítói kiesés és adminisztrátori helyreállítás

A szimulátor hibamódja 503 válasszal visszautasítja az új szállítói kérést. A rendelés elfogadott állapota és készlete megmarad. A worker legfeljebb három hívást tesz 2/4 másodperces késleltetéssel, majd a feladat `dead`, a rendelés `failed`. A felhasználó ezt a böngészőben látja. A Prometheus `MaisonDeadLetters` figyelmeztetése megjelenhet; a JSON-log a rendelésazonosítót és a hibatípust tartalmazza.

Az üzemeltető bizonyítja a szállítói hibát, kikapcsolja a szimulált kiesést, majd hitelesített retryt indít. A régi rendelés teljesül, további készletcsökkentés nélkül. A rendszer nem ad automatikusan `paid` státuszt és nem szimulál valódi pénzügyi tranzakciót.

**Siker:** a három hiba és ugyanannak a rendelésnek a későbbi teljesítése bizonyított. Automatizálás: `recovery`.

## 4. Worker eltűnése külső nyugtázás után

A legveszélyesebb ablak: a szállító már elfogadta a munkát, de a helyi ACK még nem commitolódott. A teszt leállítja a workert, létrehoz egy rendelést, lease-t vesz fel, elvégzi a külső hívást, majd az ACK szándékosan elmarad. A worker újraindítása után a lejárt lease átvehető. Ugyanarra a rendelésre a szállító ugyanazt a nyugtát adja vissza.

**Siker:** két feldolgozási kísérlet, egy rendelés és azonos szállítói nyugta. A teszt nem állít általános elosztott exactly-once működést. Automatizálás: `external_commit_before_worker_ack` és a stale-ACK egységteszt.

## 5. Rendelési adatbázis visszaállítása

A SQLite online backup API lezárt pillanatfelvételt készít. A script új Compose-projekt és új adat-volume alatt visszatölti, majd az összes rendelés ID/státusz/összeg és minden készlet értékét összehasonlítja. `PRAGMA integrity_check` is fut. Létező DB-t a restore parancs nem ír felül.

**Siker:** azonos üzleti állapot és mért helyreállítási idő. A vizsgált mentésben minden feladat kész. A szállító külön rendszer: a rendelési DB mentése nem menti annak nyugtatárát. Ez a teszt az alkalmazásadatok helyreállítását bizonyítja; a teljes gép elvesztésénél mindkét volume mentése vagy a külső szállító egyeztetési eljárása szükséges. A mintafutásban RPO = 0 rendelés a mentési pillanathoz képest; az azóta elfogadott rendelésekre ez nem vonatkozik.
