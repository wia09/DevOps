# Üzemeltetési és helyreállítási eljárás

Minden parancs a repository gyökeréből fut. A példák a `dev` környezetre vonatkoznak. Stagingnél a `deploy/staging.env` fájl és a 8082-es port szükséges. Előbb azonosítsd a környezetet; ne törölj globálisan Docker-erőforrásokat.

## Az API nem elérhető

1. `docker compose --env-file deploy/dev.env ps` – futás és health külön ellenőrzendő.
2. `docker compose --env-file deploy/dev.env logs --tail 100 api` – indítási hiba vagy `api_db_error` keresése. Titkot ne másolj a jegyzőkönyvbe.
3. `Invoke-RestMethod http://localhost:8080/healthz` a folyamatot, `/readyz` a DB-hez kötött készenlétet ellenőrzi.
4. Ellenőrizd a portütközést, a helyi secret-file meglétét, az adat-volume elérhetőségét és a lemez szabad helyét.
5. Az ok javítása után `scripts/dev.ps1 up`; GitOps által kezelt stagingnél reconcile. Végül valódi katalóguslekérés és rendelési ellenőrzés szükséges.

## Megakadt feldolgozás

Az API működhet akkor is, ha a worker nem. Nézd meg a `maison_worker_heartbeat_age_seconds`, `maison_jobs` és `maison_oldest_unfinished_seconds` jeleket, majd a worker naplóját:

```powershell
docker compose --env-file deploy/dev.env logs --tail 100 worker shipping
docker compose --env-file deploy/dev.env exec -T worker python -m maison.health worker
```

Leállt worker: az ok javítása után Compose/GitOps-egyeztetés. Az elhagyott feladat alapértelmezésben 10 másodperces lease-lejárat után vehető át. A lease lejárata nem garantálja a külső művelet elmaradását; a szállítói idempotencia ezért kötelező.

Windows Docker Desktop alatt a hostról csatolt secret-file olvasása is megakadhat a fájlmegosztás hibája miatt. Az adminisztrátori titkot ezért a folyamat induláskor ellenőrzi és memóriában tartja; rendelésenként nem olvassa újra a host fájlrendszerét. Titokcsere után az érintett szolgáltatásokat újra kell létrehozni. A hiányzó vagy túl rövid indulási titok továbbra is blokkolja az indulást.

Ha a Docker a worker célzott újraindításánál `did not receive an exit event` hibát ad, előbb készíts online mentést a rendelési és szállítói adatbázisról. Az aktív konténerek azonosítása után Docker Desktop-újraindítás válhat szükségessé. Ez a motor összes futó konténerét rövid időre érinti; a named volume-okat és titkokat nem szabad törölni. Utána readiness, worker-életjel és a függő rendelés végállapota is ellenőrzendő.

## Szállítói kiesés

Bizonyíték: `job_retry` események azonos rendelési ID-val, három próbálkozás, `failed` rendelés és `dead` feladat. A szimulátor hibamódja kontrolláltan reprodukálható:

```powershell
docker compose --env-file deploy/dev.env exec -T api python -m maison.ops fault-on
# A böngészőben küldj be egy új demórendelést; várd meg a hibás állapotot.
docker compose --env-file deploy/dev.env exec -T api python -m maison.ops fault-off
# A felületen látható saját rendelési ID-val:
docker compose --env-file deploy/dev.env exec -T api python -m maison.ops retry <rendeles-uuid>
```

A konténeres ops eszköz a secret-file-ból olvassa az admin tokent; nem kell azt terminálba másolni. Sikeres helyreállítás: ugyanaz a rendelés `fulfilled`, van szállítói nyugta, nincs további készletcsökkentés, a dead-letter gauge nullára tér vissza. A Prometheus riasztása a következő scrape/evaluation után oldódik.

A teljes, automatikus változat: `docker compose --env-file deploy/dev.env exec -T api python -m maison.ops recovery`. Ez tesztrendelést hoz létre és készletet fogyaszt; korlátlanul ne ismételd ugyanazon demóadatokon.

## Rendelési mentés és új környezetbe visszatöltés

Az alkalmazás SQLite online backup API-t használ. Nyitott WAL-adatbázis puszta fájlmásolásával ne készíts mentést. Az egyértelműen bizonyított, automatikus eljárás:

```powershell
py scripts/verify.py
```

Ennek `backup_restore` lépése lezárt mentést készít, új projektet és üres volume-ot hoz létre, immutable read-only módban beolvassa a mentést, integrity checket futtat, majd indulás után összeveti az üzleti állapotot. A meglevő adatbázis felülírása tiltott. A mentés pillanatához viszonyított adatvesztést és a visszatöltés idejét a JSON rögzíti.

Kézi rendelési mentés a konténeren belül, egy új fájlnévvel:

```powershell
docker compose --env-file deploy/dev.env exec -T api python -m maison.ops backup /data/backup-2026-12-10.db
```

A fájl ekkor ugyanazon adat-volume-on van: ez a logikai mentési művelet demonstrációja, **nem külön tárolón lévő katasztrófavédelmi mentés**. Külső tárolásnál titkosított, hozzáférésvédett és retentionnel kezelt másolat szükséges. A verification script a snapshotot a gazdagépre továbbítja; nem támaszkodik tmpfs-en működő `docker cp` viselkedésre.

Helyreállítási határ: a szállítói nyugtatár külön állapot. A bizonyított restore lezárt, kész feladatokat tartalmazó rendelési adatbázisra vonatkozik. Teljes gépvesztésnél a szállítói volume-ot is konzisztensen menteni kell, vagy valódi külső szállítónál egyeztetni a rendelési ID-kat. Ez a régebbi, egyadatbázisos próba nem igazol aktív feladatokat tartalmazó kettős restore-t; az új teljes rendszerpróbát a következő szakasz írja le.

## Teljes rendszer helyreállítása folyamatban lévő munkával

A `py scripts/verify.py` `full_system_backup_restore` lépése már mindkét tartós adattárat ellenőrzi. Az eredeti API, worker és szállítószimulátor leáll, mielőtt a két SQLite online backup elkészül. Az eredeti adatírókat a visszaállított rendszer mellett nem indítjuk újra: ez megakadályozza, hogy két példány dolgozza fel ugyanazt a mentési állapotot.

A próbában van egy `pending` rendelés és egy `processing` feladat, amelyhez a szállító már tartós nyugtát írt, de helyi ACK még nem történt. A `maison.recovery` csomagja az `orders.db`, `shipping.db` és `manifest.json` fájlokat tartalmazza, adatbázisonként SHA-256 ellenőrzőösszeggel. Titokfájlt nem tartalmaz. A nyers mentés kizárólag a Gitből kizárt `.runtime` alatt marad; bizonyítékként csak a metaadatok kerülnek a repositoryba.

A restore **két új, üres volume-ra** történik. A program előbb a teljes csomag tartalmát, méretét, hash-eit és mindkét adatbázis integritását ellenőrzi, és nem ír felül meglévő DB-t. Az újraindítás előtti állapot pontosan egyezik a manifeszttel. Indulás után a lejárt lease átvehető; a régi nyugta változatlanul visszatér, a várakozó rendelés is teljesül, további készletcsökkentés és dupla szállítás nélkül. A `verification.json` rögzíti a kezdeti feladatállapotokat, az RTO-t, az RPO-t és a végső üzleti állapotot.

Ez leállított adatírókkal készített, egygépes konzisztens mentés. Nem folyamatos rendelkezésreállású backup és nem két aktívan változó adatbázis egymástól független másolása. A `create --quiesced` kapcsoló az üzemeltető ilyen előfeltételét jelzi; önmagában nem állítja le a szolgáltatásokat. A teljes ellenőrző script végrehajtja és ellenőrzi a leállításokat.

## Hibás kiadás visszaállítása – eljárás

Elsőként állapítsd meg: alkalmazásimage-, konfiguráció- vagy adatprobléma történt-e. A korábbi image csak kompatibilis sémával biztonságos. GitOpsnál a rossz promotion commitot vond vissza Gitben, majd futtasd a reconcile-t. A manuális futó konténer átírása nem tartós javítás. A [delivery dokumentum](DELIVERY.md) részletezi a lépéseket.

## Rövid incidensjegyzőkönyv

Egy helyi, végrehajtott kísérlet gépi bizonyítéka: `evidence/local/verification.json` és `observability.json`.

| Mező | Kontrollált szállítói incidens |
| --- | --- |
| Hatás | Az új rendelés elfogadott, de nem teljesül; készlete foglalva marad |
| Jel | Worker HTTPError, növekvő próbálkozásszám, dead-letter és riasztás |
| Ok | A szállítószimulátor kontrollált 503 hibamódja |
| Beavatkozás | Hibamód kikapcsolása, hitelesített retry ugyanarra a rendelésre |
| Visszaellenőrzés | Fulfilled állapot, nyugta, változatlan egyszeres készletfoglalás, dead=0 |
| Tartós kontroll | Hárompróbás korlát, lease-token, szállítói idempotencia, automatikus hibaút-teszt |

Tanulság: a HTTP 201 csak a rendelés tartós elfogadását bizonyítja. A felhasználói sikerhez a háttérfeldolgozás eredményét is meg kell figyelni. Rendelési adatot helyreállítás címén sem szabad ellenőrizetlenül törölni.
