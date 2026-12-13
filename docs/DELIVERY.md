# Kiadás, GitOps és visszaállítás

## Végrehajtott kiadás

Az aktuális `v1.2.0` forráscommitja `bf51fa63d50f68fe08381f4038613a4129275c1a`. A [CI](https://github.com/wia09/DevOps/actions/runs/49122270988) és a [kiadási workflow](https://github.com/wia09/DevOps/actions/runs/49123073754) sikeres. A workflow az `e00f09bb0c947e0aa46a1e906dbe12bcd119eedb` botcommittal frissítette a staging kívánt állapotát. A korábbi v1.0.0 és v1.1.0 történeti kiadásként megmarad.

Publikált, anonim letöltéssel ellenőrzött artifact:

```text
ghcr.io/wia09/devops@sha256:9242c527f9e2c53eb134ab22c95d12cf5184a730172bc58d2b7e8b1fb7139db3
```

A `deploy/staging.json` ezt az image-et írja elő; a december 13-i telepítési és rendelési próba ennek futását igazolta. Indított staging mellett a verzió visszaolvasható a `http://localhost:8082/readyz` végponton. A release-image konfigurációs digestjét a registry manifestjéből is összevetjük a scanner döntésében szereplő image-ID-val; így a publikált és vizsgált artifact azonossága ellenőrizhető. A korábbi sikeres próba nem jelenti azt, hogy a helyi konténerek folyamatosan futnak.

A [GitHub Release](https://github.com/wia09/DevOps/releases/tag/v1.2.0) a forrásverzióhoz ad tartós kiadási hivatkozást. A letöltött CI/release artifactokat az `evidence/remote/v1.2.0` is megőrzi, azok SHA-256 értékét letöltéskor ellenőriztük.

## Artifact útja

Forráscommit → friss tesztkörnyezet → automatizált üzleti és helyreállítási tesztek → kiadási image és smoke → Trivy-kapu → GHCR-push → registry digest a kívánt állapotban → helyi pull controller → readiness + katalógusellenőrzés.

Az image Python-base és a scanner digestje rögzített. A GitHub actionök teljes commit-SHA-ra hivatkoznak. A kiadás `org.opencontainers.image.version` és `revision` labeleket kap. A CI-artifactokban ott az image-ID, forrásfájlok hash-e, időpont, napló, vizsgálati döntés és SBOM. A CycloneDX leltár az image operációs rendszerének csomagjait is tartalmazza. [Trivy SBOM dokumentáció](https://trivy.dev/docs/latest/supply-chain/sbom/).

Az SBOM és hash nem digitális aláírás, és önmagában nem bizonyítja a készítő személyét. A pipeline nem állít Cosign-aláírást vagy SLSA-szintet. A registry digest a tartalom kiválasztását és ellenőrizhetőségét biztosítja; a GitHub napló a buildhez és a futási jogosultsághoz ad kontextust.

## Helyi reprodukció és a publikált kiadás

A `deploy/dev.json` Gitből építést kér, a staging manifest jelenleg a publikált GHCR-digestet választja. A controller mindkét módban a kiválasztott commitot `git archive` útján a `.runtime/gitops/<commit>` könyvtárba bontja. Gitből építéskor a build sem nem commitolt fájlokat, sem helyi titkot nem lát, és a service-ekhez immutable image-ID kerül. Registryből telepítéskor az immutable registry digest a kívánt állapot.

```powershell
py scripts/reconcile.py --environment staging --ref HEAD
```

Gitből építéskor a második futás az azonos commithoz már elkészült image-et használja; registryből telepítéskor a Docker a digesthez tartozó helyi rétegeket újra felhasználhatja. A controller a hibás Git-referenciát, a nem engedélyezett image-forrást és az egészségtelen telepítést hibával jelzi. A successful állapot csak a készenlét és egy valódi katalóguslekérdezés után kerül a helyi naplóba.

## Automatikus kiadási útvonal GitHubon

Előfeltétel: a kód `main` ágon fent van, a GitHub Actions engedélyezett, a workflow kap `packages: write` és a promotionhoz `contents: write` jogosultságot. A repositoryhoz tartozó GHCR package legyen a helyi környezetből olvasható; privát package esetén a felhasználó saját `docker login ghcr.io` bejelentkezése kell. Titkot nem szabad fájlba commitolni.

```powershell
# Példa egy KÉSŐBBI kiadásra, sikeres ellenőrzés és main push után.
# A v1.2.0 már létezik; azt nem szabad újra létrehozni vagy mozgatni.
git tag v1.3.0
git push origin v1.3.0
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

A `v1.2.0` kiadáson a `--watch --fetch --interval 5` móddal is végrehajtottuk a próbát: a manuálisan leállított staging API-t a következő egyeztetés automatikusan visszahozta, 15,381 másodperces ellenőrzött helyreállítási idővel. A megőrzött [registry/GitOps bizonyíték](../evidence/remote/v1.2.0/gitops-registry.json) tartalmazza a két egyeztetést, a konténer eltérő indulási időpontjait, a sikeres readiness eredményt és az adatbázis integritását. A teszt végén a watch folyamatot leállítottuk; tartós követéshez a dokumentált parancsot futtatni kell.

## Verzióváltás és rollback

A `scripts/verify.py` a publikált `v1.1.0` konkrét `934c631ec6481c25f70d7a32909c274d523fcd01` forráscommitját archiválja és külön baseline image-et épít belőle. Az új alkalmazáskódban már létezik a hitelesített `/api/orders/{id}/receipt` funkció, a baseline-ban még nincs. A próba ugyanazon rendelésen és tartós adatokkal ellenőrzi a régi → új → régi → új futást: a végpont HTTP-státuszai rendre **404 → 200 → 404 → 200**. A rendelések és készletek végig megmaradnak. A baseline Git-objektum miatt a CI teljes Git-előzményt kér (`fetch-depth: 0`).

## A controller megszakítása és zárolása

A környezetenkénti `.runtime/gitops/<environment>.lock` most operációs rendszer által felügyelt fájlzár. Windows alatt `msvcrt.locking`, Linux alatt `fcntl.flock` működik. A zárolófájl megmaradása normális: a tulajdonjogot a kernel tartja, és a folyamat kényszerített megszűnésekor is elengedi. Élő vezérlő mellett a zárfájlt tilos törölni: az új fájlnévhez tartozó másik inode párhuzamos vezérlőt engedhetne be.

A `tests/test_reconcile.py` valódi gyermekfolyamattal ellenőrzi a kizárást, megöli a zároló folyamatot, majd ugyanazon fájlnév mellett új zárolást vesz fel. Külön próba ellenőrzi a kivétel utáni feloldást és a külső parancs időkorlátját. A Git-archívum ideiglenes könyvtárban készül, és csak teljes kibontás után kapja meg az új `snapshots-v2/<commit>` nevet. Félbemaradt kibontás nem lesz érvényes cache-találat.

Régi verzióról frissítéskor egy korábbi, **könyvtárként** létrehozott zár külön migrációt igényel. Előbb állíts le minden régi controllert, ellenőrizd, hogy valóban nincs futó példány, majd csak az üres régi zárkönyvtárat távolítsd el. A program ezt nem törli automatikusan, mert a régi formátumból nem állapítható meg biztonságosan a tulajdonos. A külső parancsok 300 másodperces időkorlátot kapnak.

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
