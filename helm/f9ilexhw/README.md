# f9ilexhw Helm-chart

Telepítés vagy frissítés a projekt gyökeréből:

./deploy.sh

A konfiguráció a values.yaml fájlban módosítható.
A Python-image-nek minden érintett csomópont helyi tárolójában
elérhetőnek kell lennie, mert az imagePullPolicy alapértéke Never.

A backend és a terhelésgenerátor azonos image-beállítást használ.
A backend kezdeti példányszáma telepítéskor kerül megadásra;
frissítéskor a HPA kezeli a példányszámot.

Eltávolítás:

helm uninstall f9ilex-webapp -n f9ilex

A részletes leírás és a teszteredmények a projekt fő README.md fájljában találhatók.
