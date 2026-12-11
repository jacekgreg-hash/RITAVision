# V3.10.11 — validation des fichiers de déploiement

Trois points de la revue de la V3.10.8 sont soldés.

## 1. `rita.conf` et les alertes passent leurs propres outils

`nginx` et `promtool` ne sont pas installés sur ce poste, et les installer pour
un test unique n'a pas de sens. Les deux images officielles suffisent :

```
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "$(pwd -W)/deploy/observabilite:/etc/prometheus:ro" \
  prom/prometheus:latest promtool check config /etc/prometheus/prometheus.yml

# nginx : certificats auto-signés, puis rita.conf monté en conf.d
```

Résultats :

- `promtool check config` (3.17.0) : `SUCCESS: prometheus.yml is valid`,
  `SUCCESS: 6 rules found` ;
- `nginx -t` (1.31.11) : `configuration file /etc/nginx/nginx.conf test is
  successful`.

Le test nginx exigeait deux précautions : des certificats existants (sinon
`nginx -t` échoue sur le `ssl_certificate` avant même de lire le reste) et le
double slash dans `-subj "//CN=rita.example.com"`, sans quoi MSYS convertit le
chemin en chemin Windows.

Ce qui reste : refaire les deux tests sur la machine cible **après**
remplacement de `rita.example.com` et des chemins de certificats. La mention
« non validés par leurs outils » de `CHANGELOG_V3_10_8.md` est remplacée, et
`docs/DEPLOIEMENT.md` porte la commande de contrôle à rejouer.

## 2. Banc de classement à 10/10

Traité en V3.10.9 : plus aucun `xfail` dans
`sources_tarifaires/tests/test_classement_banc.py`, planchers `TOP1_MIN = 9` et
`TOP5_MIN = 10`.

## 3. Dépôt rangé

Traité en V3.10.10 : sources Flutter versionnées (24 fichiers), artefacts
ignorés.

## 🧪 Tests

`python -m pytest tests sources_tarifaires/tests` → **149 passed**.
