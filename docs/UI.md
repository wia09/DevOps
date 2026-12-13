# A rendelési központ bemutatása

Belépési pont: [http://localhost:8080](http://localhost:8080). Az oldal saját HTML/CSS/JavaScript felület; nem igényel frontend buildet vagy külső hálózatról betöltött erőforrást. Mobilon összecsukható menü, egymás alá rendeződő kártyák és kosár működik.

## Javasolt, ötperces bejárás

1. **Áttekintés:** a rendelés útja mellett látható az API és az adatbázis elérhetősége, valamint a worker életjele. A négy számláló a teljes környezet feladatait és SLI-jét mutatja. A legutóbbi rendelések kizárólag az adott böngészőlaphoz tartoznak.
2. **Készülékek:** tegyél két különböző készüléket a kosárba, módosítsd a mennyiséget, és küldd el kitalált vásárlói jelöléssel. A készlet véges; egy sikeres próba ténylegesen csökkenti.
3. **Rendelések:** válaszd ki az új rendelést. Ellenőrizd a tételeket, az összeget, a feldolgozási kísérleteket és a `SHIP-…` bizonylatot. A teljesült rendelésnél töltsd le a demó JSON-bizonylatot is. Az „Azonos kérés újraküldése” gomb a változatlan kérést küldi újra; az eredmény HTTP 200 és ugyanaz az azonosító.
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

A felület nem tartalmaz adminisztrátori titkot vagy szállítási hibakapcsolót. A teljes szolgáltatáskiesést és visszaállítást az [üzemeltetési eljárás](RUNBOOK.md) és az elkülönített `scripts/verify.py` ellenőrzi. A korábbi [UI-ellenőrzés](../evidence/local/ui-review.json) böngészőből vezérelt helyi bejárás. Az új `tests-ui/orders.spec.cjs` már önálló, CI-ben futó regressziós csomag; a `scripts/browser_check.py` ehhez külön, üres adatú Compose-projektet indít és takarít el.

## Automatizált böngészőtesztek

A rögzített Playwright-verzió és npm lockfile csak az ellenőrzés fejlesztői függősége. A futási image nem tartalmaz Node-ot vagy npm-csomagokat. A [hivatalos CI-eljárást](https://playwright.dev/docs/ci) követő workflow Chromiumot telepít, majd négy böngészőtesztet futtat pontosan az előzőleg ellenőrzött image-en; kiadáskor pontosan a publikálandó image-en.

1. Többtermékes kosár, mennyiségváltoztatás, rendelés, teljesülés és tényleges JSON-bizonylatletöltés, tartalmi összevetéssel.
2. A szerver már elfogadta a rendelést (201), de a böngésző válaszát megszakítjuk. Oldalfrissítés után az újraküldés ugyanazzal a kulccsal és tartalommal 200-at és ugyanazt az ID-t adja; a készlet egyszer csökken.
3. Hibás többtételes kérés 404-et kap, a készlet változatlan; a javított kérés 201-et kap és teljesül.
4. Mobilmenü, kosárba helyezés és eltávolítás, vízszintes túlcsordulás nélkül.

A bizonyíték JSON-riporter és tesztnapló. Nincs automatikus újrapróbálás, amely elfedné az első hibás futást. A hálózati hiba a [route.fetch / route.abort](https://playwright.dev/docs/api/class-route) módszerekkel az igazi API-commit után történik. Trace/HAR rögzítés nincs, és a kulcsok összehasonlítása hiba esetén sem írja ki a nyers tokeneket.

Fejlesztői futtatás Node.js 18+ és telepített Chromium mellett:

```powershell
npm ci --ignore-scripts
npx playwright install chromium
# Előtte py scripts/verify.py; az ott tesztelt image az alapértelmezés:
py scripts/browser_check.py
```
