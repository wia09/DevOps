# Architektúra és döntések

## Rendszerhatár

A Maison Orders egy fiktív mobilwebáruház rendelésfeldolgozó szelete. Egyéni projektnek megfelelően a katalógus három seedelt készülékből áll. Az érdemi üzleti feladat az elfogadott rendelés megbízható eljuttatása a szállítói előkészítésig. A szállító helyi HTTP-szimulátor, saját tartós állapottal. Nincs külső adatbázis, e-mail, valós ügyféladat vagy fizetési szolgáltatás.

```mermaid
flowchart LR
  U[Böngésző / API kliens] -->|HTTP · localhost:8080| A[API és statikus felület]
  A -->|Egyetlen tranzakció| D[(SQLite: készlet, rendelés, outbox)]
  W[Worker] -->|Lease és ACK| D
  W -->|HTTP + idempotens rendelésazonosító| S[Szállítószimulátor]
  S --> SD[(SQLite: szállítói nyugták)]
  P[Prometheus] -->|/metrics · 5 mp| A
  G[Grafana] --> P
  Git[Git kívánt állapot] --> R[Helyi pull vezérlő]
  R --> C[Compose: hálózat, volume, konténerek]
```

## Adatok és konzisztencia

Az `orders`, `items`, `products` és `jobs` ugyanabban a SQLite-adatbázisban vannak. Rendeléskor `BEGIN IMMEDIATE` zárolja az írási tranzakciót; a készletcsökkentés feltételes `UPDATE ... WHERE stock>=quantity` művelet. Minden tétel készlete, a rendelés és az outbox-bejegyzés együtt commitolódik. Egy későbbi hibás tétel mindent visszagörget. Az ár egész forintban, a szerver katalógusából származik.

Az idempotenciakulcshoz normalizált payload-hash és a kliens által generált rendelési token hash-e tartozik. Az ismétlés ugyanazt a rendelést adja vissza. Más payload vagy más token ugyanazzal a kulccsal 409 választ kap. A token a rendelés lekérdezéséhez kell; sem a nyers token, sem a vásárlói jelölés nem kerül alkalmazásnaplóba.

A worker rövid tranzakcióban lease-t vesz fel, a hálózati hívás közben nem tart DB-írózárat. Alapértelmezett lease: 10 másodperc, HTTP-timeout: 3 másodperc. Ha a worker eltűnik, a lease lejárta után másik futás átveheti. Véletlen lease-token akadályozza, hogy egy régi worker felülírja az új tulajdonos eredményét.

A külső HTTP-művelet és a helyi adatbázis-ACK nem lehet egyetlen ACID-tranzakció. A szállító ezért a rendelésazonosítóra támaszkodó idempotenciát és egyedi adatbáziskulcsot használ. **At-least-once feldolgozás** történik; nincs általános „exactly once” ígéret. Az ACK előtti leállás tesztje ugyanannak a nyugtának a visszaadását ellenőrzi.

Átmeneti hibák után 2, majd 4 másodperces késleltetés következik. A harmadik hiba lezárt `dead` feladatot és `failed` rendelést eredményez. A készlet foglalva marad, mert az elfogadott rendelés megőrzése elsődleges. Adminisztrátori újraindításkor a próbálkozásszámláló nullázódik; a készlet nem csökken újra. Lemondási/visszatérítési folyamat nincs a rendszerhatárban.

## ADR-001 – Python standard library és SQLite

**Döntés:** Python 3.13, standard library HTTP-szerver, sqlite3, unittest. Nincs alkalmazásszintű pip- vagy npm-függőség. A futási image-ből a buildhez örökölt pip is eltávolításra kerül; az első Trivy-futás annak vendorizált csomagjaiban jelzett HIGH hibákat.

**Indok:** a kurzus fő tárgya a szállítás és üzemeltetés. A kevés függőség átlátható adatkonzisztenciát és kis artifactot tesz lehetővé. Az eredeti webáruház sokkal nagyobb, külső DB-re és integrációkra támaszkodik, ezért annak teljes migrálása a határidőhöz és egy főhöz rosszabb arányú lenne.

**Korlát:** a standard library HTTP-szervere helyi oktatási használatra szolgál. Nyilvános webshophoz termelési alkalmazásszerver, TLS, hitelesített fiókok, limitálás és külön biztonsági tervezés kellene. A SQLite egy host megosztott helyi volume-ján működik; többgépes, hálózati fájlrendszeres skálázásra nem ezt választanánk. Több hostnál PostgreSQL és külön queue indokolt.

## ADR-002 – Compose a helyi deklaratív infrastruktúrához

**Döntés:** Kubernetes és Helm helyett Docker Compose. A szolgáltatások, hálózat, két adat-volume, titokcsatolás, portok, erőforráskorlátok, security opciók, újraindítás és készenlét kódban szerepelnek.

**Indok:** egyetlen munkaállomáson, egyetlen API és worker esetén nincs többnode-os ütemezési igény. A Compose az elvárt deklaratív telepítést és környezetszétválasztást kisebb üzemeltetési költséggel adja. A healthcheck és `depends_on: service_healthy` az indítás készenlétét kapcsolja össze; a futás közbeni függőségi hibákat maga a worker kezeli. [Docker dokumentáció](https://docs.docker.com/compose/how-tos/startup-order/).

**Megfeleltetés:** Kubernetes namespace helyett külön Compose project; PVC helyett named volume; Deployment-image-csere helyett Compose-egyeztetés; probe helyett healthcheck; ConfigMap/Secret helyett deklaratív environment és helyi secret-file.

**Korlát:** ez egy hostra vonatkozó alternatíva. Nem bizonyít Kubernetes-kompetenciát, többnode-os hibatűrést, rolling update-et vagy megszakítás nélküli kiadást. Image-cserekor rövid szolgáltatáskiesés lehet. A 30 napos rendelkezésreállási SLO cél, nem a helyi demonstrációból bizonyított állítás.

## ADR-003 – IaC és konfigurációkezelési felelősség

**Döntés:** Compose kezeli a konténeres infrastruktúrát; a Dockerfile az immutable futási környezetet; a bootstrap csak a véletlen helyi titkot és az indulást; Git a verziózott konfigurációt. OpenTofu nem készít felhős erőforrást, Ansible nem konfigurál VM-et, mert ezek nincsenek a rendszerhatárban.

| Elvárt képesség | Megoldás és ellenőrzés |
| --- | --- |
| Infrastruktúra deklarációja | Compose service/network/volume; `docker compose config --quiet` |
| Reprodukálható csomag | Digesttel rögzített base image, Dockerfile, ugyanaz a kód tesztben és image-ben |
| Konfiguráció állapotának megőrzése | Gitben tárolt Compose, dev/staging beállítások, monitorozási provisioning |
| Idempotens újrafuttatás | Bootstrap nem generál újra létező titkot; Compose a kívánt állapotot egyezteti |
| Környezetek izolálása | Külön projektnevű hálózat, volume, port és secret-file |
| Ellenőrizhető változtatás | Git diff, archivált commit, készenléti és üzleti ellenőrzés |

A Docker Desktop telepítése és a gazdagép operációs rendszere dokumentált előfeltétel; ezek automatikus menedzselését a projekt nem állítja. Későbbi távoli Linux-host esetén az OS és Docker telepítése Ansible-feladat lehetne; több felhős hostnál OpenTofu lenne indokolt.

## ADR-004 – Pull alapú GitOps és immutable artifact

**Döntés:** Argo CD helyett kis, auditálható helyi vezérlő. A vezérlő az archivált Git-commitból telepít, helyi buildet immutable image-ID-ra old fel, vagy a release workflow által beírt GHCR-digestet tölti le. A munkakönyvtárba írt, nem commitolt változás nem lesz kiadás.

A CI a kódot és artifactot ellenőrzi; a release automatizmus frissíti a kívánt állapotot; a helyi vezérlő valósítja meg. A `--watch --fetch` módban a Git és a futás állapota 30 másodpercenként egyeztetődik. A controller Docker-hozzáférése erős jogosultság: kizárólag a saját, megbízható repository követésére szolgál. A kiadás és driftjavítás bizonyítékát az evidence index jelöli.

**Korlát:** a vezérlő nem magas rendelkezésreállású platform, és alapértelmezetten csak a futtatása alatt egyeztet. Hibás desired state esetén hibával jelez, nem írja át önállóan a Git-történetet. Tartós rollbackhez a kívánt állapot Git-revertje kell.

A továbbfejlesztett zárolás kernel által tartott fájlzár, amely a folyamat megszűnésével automatikusan oldódik. A Git-archívum csak teljes kibontás után kap végleges nevet. A böngészőtesztek fejlesztői Node/Playwright-függőségei külön lockfile-ban vannak; nem kerülnek az alkalmazásimage-be. A `maison.recovery` a két adatbázist leállított adatírók mellett együtt menti és új volume-okra tölti vissza; ez a helyi szállítószimulátor teljes állapotát is bevonja a bizonyított restore-határba.

## ADR-005 – Titkok és artifact biztonsága

Az admin API és a szállító szimulátora legalább 32 karakteres generált bearer titkot kér. Titok nem szerepel environment értékben, image-build argumentumban vagy Gitben. A rendelési tokeneket a kliens generálja; a DB csak hash-t tárol. A konténerek UID 10001 alatt, read-only root filesystemmel, capabilityk nélkül futnak. A valódi DB- és integrációs hozzáférések nem szükségesek.

A Compose secret-file oktatási megoldás, nem titkosított Vault. A gazdagép és Docker-admin hozzáférhet. A mentés és a helyi `.runtime` adatai is csak a gazdagépen maradnak. A monitoring image-ek digesttel rögzítettek, de az alkalmazásimage-re kiállított vizsgálati eredmény nem jelenti automatikusan a teljes Docker Desktop vagy minden opcionális image auditját.

A Linux bootstrap a titok szülőkönyvtárát 0700, a külön csatolt fájlt 0644 módra állítja. A host más felhasználója a szülőkönyvtáron nem léphet át, a konténer UID 10001 felhasználója viszont a bind-mountolt fájlt olvashatja. A Compose fájlalapú secretjeinek UID/GID-átírására nem támaszkodunk.
