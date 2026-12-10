# A rendelési központ bemutatása

Belépési pont: [http://localhost:8080](http://localhost:8080). Az oldal saját HTML/CSS/JavaScript felület; nem igényel frontend buildet vagy külső hálózatról betöltött erőforrást. Mobilon összecsukható menü, egymás alá rendeződő kártyák és kosár működik.

## Javasolt, ötperces bejárás

1. **Áttekintés:** a rendelés útja mellett látható az API és az adatbázis elérhetősége, valamint a worker életjele. A négy számláló a teljes környezet feladatait és SLI-jét mutatja. A legutóbbi rendelések kizárólag az adott böngészőlaphoz tartoznak.
2. **Készülékek:** tegyél két különböző készüléket a kosárba, módosítsd a mennyiséget, és küldd el kitalált vásárlói jelöléssel. A készlet véges; egy sikeres próba ténylegesen csökkenti.
3. **Rendelések:** válaszd ki az új rendelést. Ellenőrizd a tételeket, az összeget, a feldolgozási kísérleteket és a `SHIP-…` bizonylatot. Az „Azonos kérés újraküldése” gomb a változatlan kérést küldi újra; az eredmény HTTP 200 és ugyanaz az azonosító.
4. **Bemutatóműhely:** futtasd az ismételt beküldést. A műhely előtte/utána katalóguslekéréssel mutatja meg a készletet. Ezután próbáld ki a hibaútat: egy létező és egy ismeretlen termék együtt HTTP 404-et okoz. A létező termék készlete visszagördül. A „Javított kérés elküldése” eltávolítja a hibás tételt, majd végigköveti a valódi rendelést.
5. **A projekt működése:** nézd meg a komponenseket és a kiadás útját, majd nyisd meg a CI futásait, a kiadások SBOM-ját és a Grafana dashboardot. A technikai értékeléshez a repository és a futási bizonyítékok tartoznak.

## Mit jelentenek az adatok?

- Az API és az adatbázis státusza a `/readyz` sikeres adatbázis-olvasásán alapul. A worker aktív, ha a `/metrics` szerint életjele legfeljebb 15 másodperces. Ez nem igazolja önmagában a szállítási szolgáltatás állapotát.
- Az SLI az elmúlt 30 nap legalább 30 másodperce elfogadott rendelései közül a legfeljebb 30 másodperc alatt teljesültek aránya. A cél 99%. A szándékos hibapróbák is rontják; a felület nem helyettesíti a valós értéket egy előre beírt sikeraránnyal. Minta nélkül „—” látszik.
- A rendelési lépések a pillanatnyi adatbázis-állapotot magyarázzák. A rögzítés és a legutóbbi állapotváltozás ideje valós. Nem állítunk külön történeti eseménynaplót, nem találunk ki köztes időbélyegeket.
- A műhely HTTP-kódjai a `fetch` válaszai. A készlet előtte/utána összevetése egy rövid mérési ablak; másik böngészőből indított párhuzamos rendelés hatással lehet rá. Az izolált rollback- és idempotenciatesztek ettől függetlenül CI-ben is futnak.

## Követési hozzáférés és hibahelyzet

A böngésző `sessionStorage` tárolójában marad a rendelési token és a változatlan újraküldéshez szükséges kérés. A token nem szerepel a felületen vagy URL-ben. Régebbi felülettel létrehozott rendelés követhető marad; a hiányzó eredeti kérés miatt az újraküldés gombja annál nem jelenik meg.

Bizonytalan POST-válasznál a kérés elküldés előtti példánya megmarad. Az új rendelés és kosármódosítás addig tiltott, amíg ugyanazt a kérést biztonságosan újra nem küldjük. A műhelyből indított bizonytalan kérés is a Készülékek nézetben küldhető újra. Ismert 4xx hiba után új kérés készíthető. A böngészőlap bezárása után az adatbázisban továbbra is megmaradnak a rendelések, de a helyi hozzáférés elveszik.

A felület nem tartalmaz adminisztrátori titkot vagy szállítási hibakapcsolót. A teljes szolgáltatáskiesést és visszaállítást az [üzemeltetési eljárás](RUNBOOK.md) és az elkülönített `scripts/verify.py` ellenőrzi. Az alap backend-folyamatok automatizált tesztjei mellett a felület bejárását és a képernyőképeket az [UI-ellenőrzés](../evidence/local/ui-review.json) rögzíti; ez nem állít CI-ben futó böngészőtesztet.
