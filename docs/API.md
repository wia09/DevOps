# API használata

Alapcím: `http://localhost:8080`. JSON-válaszok, egész forintos árak, UUID rendelésazonosítók. Éles ügyféladatot ne küldj a bemutatórendszernek.

| Metódus és útvonal | Eredmény |
| --- | --- |
| `GET /api/products` | Katalógus és aktuális készlet |
| `POST /api/orders` | Rendelés és tartós háttérfeladat létrehozása; 201, ismétlésre 200 |
| `GET /api/orders/{id}` | Saját rendelés státusza és nyugtája, bearer order-tokennel |
| `GET /api/orders/{id}/receipt` | Teljesült rendelés demó feladási bizonylata JSON-ban, ugyanazzal a bearer order-tokennel; folyamatban lévő rendelésre 409 |
| `POST /api/admin/orders/{id}/retry` | Failed rendelés újraindítása admin tokennel; 202 |
| `GET /healthz` | Folyamat életjele |
| `GET /readyz` | DB-hez kötött készenlét és image-verzió |
| `GET /metrics` | Prometheus exposition |

## Másolható PowerShell-példa

```powershell
$token = [guid]::NewGuid().ToString() + [guid]::NewGuid().ToString()
$headers = @{
    'Idempotency-Key' = [guid]::NewGuid().ToString()
    'Order-Token' = $token
}
$body = @{
    customer = 'API demó'
    items = @(@{ sku = 'phone-a'; quantity = 1 })
} | ConvertTo-Json -Depth 4
$order = Invoke-RestMethod http://localhost:8080/api/orders -Method Post `
    -Headers $headers -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body))
$order

# Ugyanaz a kérés: ugyanaz az ID, újabb készletfoglalás nélkül.
Invoke-RestMethod http://localhost:8080/api/orders -Method Post `
    -Headers $headers -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body))

# A worker feldolgozása után fulfilled státusz és shipment várható.
Invoke-RestMethod "http://localhost:8080/api/orders/$($order.id)" `
    -Headers @{ Authorization = "Bearer $token" }
```

A token az adott rendeléshez ad hozzáférést. Ne tedd URL-be, Gitbe vagy képernyőképre. A szerver csak hash-t tárol. A böngésző ugyanilyen folyamatot használ, és a tokent az adott lap munkamenetében tartja meg.

A teljesült rendelésnél a „Demó bizonylat letöltése” gomb tényleges `.json` fájlt készít az új, hitelesített végpont válaszából. A `receipt_version: 1` séma tartalmazza a rendelési ID-t, a tételes mennyiségeket és árakat, a HUF végösszeget, a szerveroldali teljesítési időt és a szállítói nyugtát. A `kind: demo_shipping_confirmation` jelzi a bemutató jellegét; ez nem számla vagy valódi pénzügyi bizonylat. Vásárlói név és hozzáférési token nincs az exportban. Hibás hozzáférésre 404 jár.

Érvénytelen JSON vagy mennyiség: 400. Nem JSON tartalom: 415. Túl nagy payload: 413. Hiányzó termék vagy hibás rendelési hozzáférés: 404. Készlethiány vagy ütköző idempotenciakulcs: 409. Hibás admin token: 401. Átmeneti adatbázishiba: 503. A kliens által küldött árat a rendszer figyelmen kívül hagyja.

Az admin és szállítói tokenhez a bemutató során a `maison.ops` eszközt használd; nem kell a nyers titkot a terminálba másolni. A teljes hibakezelési eljárás a [runbookban](RUNBOOK.md) található.
