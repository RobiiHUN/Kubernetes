# F9ILEX – Kubernetes webalkalmazás

## 1. Alkalmazás bemutatása

Az alkalmazás három komponensből áll:

- Nginx frontend: HTML-oldal és reverse proxy.
- Python backend: JSON API és CPU-igényes számítás.
- Python terhelésgenerátor: konfigurálható, párhuzamos API-kérések.

A backend és a terhelésgenerátor ugyanazt a Docker-image-et használja.
A működési módot az APP_MODE környezeti változó választja ki.

API-végpontok:

| Végpont | Feladat |
|---|---|
| /api/message | JSON-üzenet |
| /api/info | Hostname és alkalmazásverzió |
| /api/compute?seconds=2 | Időkorlátos prímszámkeresés |
| /health | Egészségi állapot |

A számítás pozitív, véges időtartamot fogad, legfeljebb 15 másodperces
célidővel. A hibás paraméter HTTP 400 választ eredményez.

## 2. Architektúra és környezet

```mermaid
flowchart TD
    B["Böngésző / HTTP-kliens"] --> N["Nginx – NodePort 31892"]
    N --> P["Python backend – ClusterIP 5187"]
    L["Python terhelésgenerátor"] --> P
    H["HPA – 2–5 backendpéldány"] -.-> P
```

Minden alkalmazáserőforrás az f9ilex namespace-ben fut.

Tesztkörnyezet:

- Raspberry Pi-n futó universityVM virtuális gép.
- Debian GNU/Linux 13, ARM64.
- 2 virtuális CPU, körülbelül 3 GiB RAM.
- K3s v1.37.3+k3s1, egy csomópont.
- Helm v4.3.3.
- A Docker és a K3s külön image-tárolót használ.

A frontend és a terhelésgenerátor a python-backend Service DNS-nevét
használja, rögzített pod-IP-címek nélkül.

## 3. Docker-image készítése

A jelenlegi forráskód alkalmazásverziója 2.0.

Előfeltétel: működő Docker és internetkapcsolat az alapimage és a
Python-függőségek letöltéséhez.

```bash
sudo docker build -t f9ilex-python:2.0 python-app
sudo docker save f9ilex-python:2.0 | sudo k3s ctr images import -
sudo k3s ctr images ls | grep f9ilex-python
```

Az image-et a célgép architektúráján kell elkészíteni.
A vizsgált környezetben ez linux/arm64.

Az imagePullPolicy értéke Never: az alkalmazás a helyben importált
image-et használja, ezért nincs szükség registry-hitelesítésre.

A verziófrissítési kísérletben külön 1.0 és 2.0 image készült.
A repository jelenlegi forrásai a 2.0 verzióhoz tartoznak.

## 4. Kubernetes-telepítés

Előfeltételek:

- Működő Kubernetes-klaszter és megfelelő kubectl-hozzáférés.
- Metrics Server.
- Importált f9ilex-python:2.0 image.
- Az nginx-image letöltéséhez internetkapcsolat.

K3s alatt a saját felhasználói konfiguráció kiválasztása:

```bash
export KUBECONFIG="$HOME/.kube/universityvm.yaml"
```

A hagyományos YAML-telepítés tiszta környezetben:

```bash
kubectl create namespace f9ilex
kubectl apply -f manifests/python-backend.yaml
kubectl apply -f manifests/nginx-configmap.yaml
kubectl apply -f manifests/nginx-frontend.yaml
kubectl apply -f manifests/python-load-generator.yaml
kubectl apply -f manifests/python-hpa.yaml
```

Már létező namespace-t nem kell újra létrehozni.

A backend readiness és liveness ellenőrzése a /health végpontot használja.
A frontend readiness ellenőrzése a HTML-oldal elérhetőségét vizsgálja.

A frontend címe:

http://<CSOMOPONT-IP>:31892/

A tesztkörnyezetben:

http://192.168.122.29:31892/

A hagyományos és a Helm-telepítést ugyanazon erőforrásokon ne alkalmazzuk
felváltva. A végleges alkalmazást Helm kezeli.

## 5. Terhelésgenerálás

A load-generator-config ConfigMap paraméterei:

| Paraméter | Jelentés |
|---|---|
| BACKEND_URL | A backend Service címe |
| REQUEST_INTERVAL | Várakozás a kéréssorozatok között, másodpercben |
| COMPUTE_DURATION | Egy számítás célidőtartama, másodpercben |
| CONCURRENT_REQUESTS | Párhuzamos kérések száma |

A generátor folyamatosan fut, és naplózza a válaszokat, illetve a hibákat.

Vizsgált terhelési profilok:

| Profil | Interval | Duration | Concurrency |
|---|---:|---:|---:|
| Alacsony | 15 | 1 | 1 |
| Közepes | 5 | 2 | 2 |
| Magas | 1 | 10 | 10 |

A hagyományos telepítés profiljai az experiments könyvtárban találhatók.
Ezek közül egyszerre csak egyet szabad alkalmazni. A ConfigMapből
betöltött környezeti változók módosítása után a generátort újra kell indítani.

Helm-kezelés mellett például magas terhelés állítható be így:

```bash
./deploy.sh \
  --set loadGenerator.config.requestInterval=1 \
  --set loadGenerator.config.computeDuration=10 \
  --set loadGenerator.config.concurrentRequests=10
```

A jelenlegi values.yaml alacsony terhelést tartalmaz.
Az alapértékek visszaállítása: ./deploy.sh

A chart ConfigMap-ellenőrzőösszeget használ, ezért konfigurációváltozáskor
a generátor podjai automatikusan lecserélődnek.

## 6. Erőforrás-kezelés

| Komponens | CPU request | CPU limit | Memória request | Memória limit |
|---|---:|---:|---:|---:|
| Backend | 100m | 500m | 128Mi | 256Mi |
| Nginx | 50m | 250m | 64Mi | 128Mi |
| Generátor | 50m | 200m | 64Mi | 128Mi |

A request az ütemezéshez használt erőforrásigény. A CPU request a
százalékos CPU-alapú HPA-mérés viszonyítási alapja is.

A CPU limit túllépési kísérlete CPU-korlátozást, lassulást okozhat.
A memórialimit túllépése OOM miatti konténerleállást eredményezhet,
amelyet a Kubernetes újraindítás követhet.

A nagy CPU-fogyasztás a backendnél várható, mert a számítás ott történik.
Memóriatúllépést nem idéztünk elő szándékosan.

Mérés:

```bash
kubectl top pods -n f9ilex
kubectl top nodes
```

## 7. Horizontal Pod Autoscaler

A python-hpa autoscaling/v2 erőforrás:

- Minimum: 2 backendpéldány.
- Maximum: 5 backendpéldány.
- CPU-célérték: a request átlagos 50%-a.

100m CPU request mellett a cél podonként átlagosan 50m CPU.
Ez nem a teljes gép CPU-kapacitásának 50%-át jelenti.

A kezdeti példányszám kettő. Helm-frissítéskor a chart nem adja meg
újra a backend spec.replicas mezőjét, így nem ütközik a HPA-val.

Rögzített megfigyelések, különböző mérési időpontokban:

| Terhelés | HPA CPU-érték | Backendpéldányok |
|---|---:|---:|
| Alacsony, stabilizálódás után | 1% | 2 |
| Közepes | 135% | 4 |
| Magas | 178% | 5 |

A magas terhelés csökkentése után a példányszám automatikusan
visszaállt kettőre. A visszaskálázás stabilizációs időszaka megakadályozza
a rövid ingadozások miatti gyakori podlétrehozást és -törlést.

```bash
kubectl get hpa -n f9ilex
kubectl describe hpa python-hpa -n f9ilex
```

## 8. Helyreállás és frissítések

A Deployment leírja az alkalmazás kívánt állapotát és vezérli a frissítést.
A hozzá tartozó ReplicaSet fenntartja a szükséges podpéldányokat.
A Service stabil elérési pontot biztosít a változó podokhoz.

Vizsgálatok:

- Egy backendpod törlése után új pod indult; tíz HTTP-próba mind sikeres volt.
- Az egyetlen nginx-pod törlése után négy sikertelen kapcsolódást
  tizenegy sikeres HTTP-válasz követett.
- A podtörlés nem módosította a HPA által kezelt kívánt példányszámot.
- A frontend HTML-je ConfigMapből, új nginx-image nélkül módosult.
- A backend 1.0 → 2.0 rolling update-je alatt negyven HTTP-próba mind
  HTTP 200 választ adott.

A rolling update stratégiája maxUnavailable: 0 és maxSurge: 1.

A kézi nginx-telepítés subPath csatolása miatt a ConfigMap-változás
érvényesítéséhez újraindítás kellett. Helm alatt a konfiguráció
ellenőrzőösszegének változása váltja ki a podcserét.

Az egycsomópontos környezet nem biztosít csomópontszintű magas
rendelkezésre állást.

## 9. Helm-telepítés és életciklus

A chart neve f9ilexhw, a release neve f9ilex-webapp.

```bash
helm lint ./helm/f9ilexhw

helm template f9ilex-webapp ./helm/f9ilexhw \
  --namespace f9ilex

./deploy.sh

helm list -n f9ilex
helm status f9ilex-webapp -n f9ilex
helm get values f9ilex-webapp -n f9ilex --all
```

A script ellenőrzi a Helm meglétét, validálja a chartot, majd
helm upgrade --install paranccsal telepít vagy frissít.
A namespace létrehozásához a --create-namespace opciót használja.

A values.yaml módosítása után ismét a ./deploy.sh futtatandó.

Eltávolítás:

```bash
helm uninstall f9ilex-webapp -n f9ilex --wait --timeout 3m
```

Az alkalmazás chart által kezelt erőforrásai megszűnnek, a namespace
és a helyileg tárolt image-ek megmaradnak.

Újratelepítés:

```bash
./deploy.sh
```

A próbák során a Helm-telepítés, frissítés, eltávolítás és újratelepítés
is sikeres volt.

## 10. Teszteredmények és bizonyítékok

A mérési képernyőképek és terminálkimenetek helye: docs/evidence/.

A rolling update HTTP-próbájának eredménye:
docs/evidence/rolling-update-http.log.

Beadás előtt ide kerülnek a következő bizonyítékok is:

- Működő frontend és API-válaszok.
- Két különböző backend-hostname.
- Terhelésgenerátor működése és CPU-fogyasztás.
- Alacsony, közepes és magas terhelési mérések.
- HPA-felskálázás és visszaállás két példányra.
- Backend- és nginx-pod helyreállása.
- HTML-frissítés és Python rolling update.
- Helm-telepítés, frissítés, eltávolítás és újratelepítés.

A tesztek a saját ARM64 virtuális gép környezetére vonatkoznak.
Más hardveren a számítási eredmények, CPU-értékek és skálázási idők eltérhetnek.
