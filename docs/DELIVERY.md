# Kiadás, GitOps és visszaállítás

## Artifact útja

Forráscommit → friss tesztkörnyezet → automatizált üzleti és helyreállítási tesztek → kiadási image és smoke → Trivy-kapu → GHCR-push → registry digest a kívánt állapotban → helyi pull controller → readiness + katalógusellenőrzés.

Az image Python-base és a scanner digestje rögzített. A GitHub actionök teljes commit-SHA-ra hivatkoznak. A kiadás `org.opencontainers.image.version` és `revision` labeleket kap. A CI-artifactokban ott az image-ID, forrásfájlok hash-e, időpont, napló, vizsgálati döntés és SBOM. A CycloneDX leltár az image operációs rendszerének csomagjait is tartalmazza. [Trivy SBOM dokumentáció](https://trivy.dev/docs/latest/supply-chain/sbom/).

Az SBOM és hash nem digitális aláírás, és önmagában nem bizonyítja a készítő személyét. A pipeline nem állít Cosign-aláírást vagy SLSA-szintet. A registry digest a tartalom kiválasztását és ellenőrizhetőségét biztosítja; a GitHub napló a buildhez és a futási jogosultsághoz ad kontextust.

## Helyi reprodukció registry nélkül

A `deploy/staging.json` alapértelmezése Gitből építést kér. A controller a kiválasztott commitot `git archive` útján a `.runtime/gitops/<commit>` könyvtárba bontja. A build sem nem commitolt fájlokat, sem helyi titkot nem lát. A build után a service-ekhez az immutable image-ID kerül, nem a mozgatható tag.

```powershell
py scripts/reconcile.py --environment staging --ref HEAD
```

A második futás az azonos commithoz már elkészült image-et használja. A controller a hibás Git-referenciát, a nem engedélyezett image-forrást és az egészségtelen telepítést hibával jelzi. A successful állapot csak a készenlét és egy valódi katalóguslekérdezés után kerül a helyi naplóba.

## Automatikus kiadási útvonal GitHubon

Előfeltétel: a kód `main` ágon fent van, a GitHub Actions engedélyezett, a workflow kap `packages: write` és a promotionhoz `contents: write` jogosultságot. A repositoryhoz tartozó GHCR package legyen a helyi környezetből olvasható; privát package esetén a felhasználó saját `docker login ghcr.io` bejelentkezése kell. Titkot nem szabad fájlba commitolni.

```powershell
# Csak sikeres ellenőrzés után, már feltöltött main commiton:
git tag v1.0.0
git push origin v1.0.0
```

A tag workflow ellenőrzi, hogy a commit a `main` része, majd a kapuk után publikál. A staging manifestet GitHub-tokenes botcommit frissíti. A `[skip ci]` azért alkalmazható erre az egy manifestmódosításra, mert a publikált artifactot már ugyanebben a release jobban ellenőriztük. Védett `main` ág esetén a botpush elutasítható; ilyenkor a kívánt állapotot review-zott PR-en kell frissíteni. A helyi alapműködés ezt nem igényli.

A helyi vezérlő követése:

```powershell
py scripts/reconcile.py --environment staging --ref origin/main --fetch --watch
```

GitOps mellett egy környezetnek egy tulajdonosa van. Ne futtass ugyanarra a staging projektre párhuzamosan kézi `dev.ps1 up staging` telepítést és másik controllert. Manuális Docker-módosítás drift: a következő egyeztetéskor a Git állapota az irányadó.

## Driftkísérlet

1. Sikeres staging reconcile után jegyezd fel a commitot és image-ID-t.
2. `docker compose --env-file deploy/staging.env stop api` – csak a saját staging szolgáltatást állítja meg.
3. Futtasd újra a controllert ugyanazzal a Git-ref-fel.
4. Ellenőrizd a `http://localhost:8082/readyz` és `/api/products` végpontot. A Git állapota változatlan, az API helyreállt.

A folyamatot a lokális evidence külön rögzíti. A GitOps-pull nem jelent internetes hozzáférést a helyi Docker daemonhoz.

## Verzióváltás és rollback

A `scripts/verify.py` két tényleges image-et épít `evidence-v1` és `evidence-v2` verzióval. Feltelepíti a másodikat, readinessből visszaolvassa a verziót, visszatér az elsőhöz, majd összehasonlítja a rendeléseket és készletet. Nem pusztán tagnevet ír át.

Élesebb GitOps-folyamatban a tartós rollback a kívánt állapot rossz commitjának visszavonása:

```powershell
git log --oneline -- deploy/staging.json
# A tényleges rossz promotion commit azonosítójával:
git revert <rossz-promotion-commit>
git push origin main
```

A controller a következő ciklusban az előző digestet állítja vissza. A konkrét commitazonosítót mindig a saját Git-naplóból kell választani. GitOps mellett egy puszta kézi image-csere csak átmeneti: a Gitben rosszul maradt állapot visszaállítaná a hibát.

## Sémaváltozás

A jelenlegi séma 1-es verziójú, a demonstrált két image ugyanazt használja. Újabb sémaszámnál a régi alkalmazás szándékosan leáll. Destruktív sémaátalakításra a bizonyított image-rollback önmagában nem ad adatrollbacket. Ilyen változtatás előtt kompatibilis, több lépéses migráció és kipróbált mentés/visszatöltés szükséges. A kurzusprojekt nem ígér tetszőleges sémaverziók közötti automatikus visszaállítást.
