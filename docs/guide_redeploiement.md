# Guide de redéploiement depuis zéro — Helios Conseil

Ce guide permet de reconstruire entièrement la maquette GNS3 et de valider sa conformité à partir du dépôt Git seul, sans configuration manuelle.

## 1. Prérequis

- Système Linux (testé sur Fedora 45, noyau 7.3.11) avec droits `sudo` pour créer l'interface bridge d'administration.
- `git`, `python3` (3.10+, testé en 3.15.3), `PyYAML`, `Jinja2`, `pytest`, `ansible-core` (testé en 2.22.1).
- `gns3` / `gns3server` (testé en 2.2.63) avec `ubridge` (`cap_net_admin,cap_net_raw=ep`).
- `docker` actif, utilisateur courant dans le groupe `docker`.
- Une paire de clés SSH locale (`~/.ssh/id_ed25519` et `~/.ssh/id_ed25519.pub`).

*Note Windows :* Ansible ne s'exécute pas nativement sous Windows. Pour tester sous Windows, utiliser WSL2 (Ubuntu) pour Ansible et la GNS3 VM pour GNS3/Docker, puis passer `--url http://<IP_GNS3_VM>:3080` à `scripts/build_gns3.py` et `scripts/bootstrap_lab.py`.

## 2. Clonage et préparation des secrets locaux

```bash
git clone https://github.com/jawherbaroudi/SAE-502.git
cd SAE-502
python3 -m pip install -r requirements.txt
cp inventaire/secrets.yml.example inventaire/secrets.yml
```

Éditer `inventaire/secrets.yml` (ignoré par Git) pour renseigner votre compte nominatif (ex. `adam`, `jawher`, `ali` ou `massinissa`) et le chemin de votre clé SSH locale.

## 3. Reconstruction des 3 images Docker libres

```bash
docker build -t helios-router:3.25 -f docker/Dockerfile.router docker
docker build -t helios-host:3.25 -f docker/Dockerfile.host docker
docker build -t helios-dmz:3.25 -f docker/Dockerfile.dmz docker
```

## 4. Tests unitaires et génération des configurations

```bash
python3 -m pytest -v
python3 outil/main.py generer
```

Les 7 fichiers générés doivent apparaître dans `build/` (`routeur_siege`, `routeur_agence`, `routeur_operateur`, `switch_siege`, `switch_agence`, `serveur_dmz`, `serveur_interne`).

## 5. Création du pont d'administration VLAN 99

```bash
sudo bash scripts/setup_admin_bridge.sh
```

Crée `br-helios-adm` (`10.10.99.254/24`) et les routes vers `10.10.40.0/24`, `10.255.0.0/30`, `172.16.50.0/24` et `203.0.113.0/30` via `R-Siege` (`10.10.99.1`).

## 6. Démarrage de GNS3, bootstrap SSH et déploiement Ansible

```bash
# Demarrer gns3server si non lance
gns3server --local --host 127.0.0.1 --port 3080 > /tmp/gns3server.log 2>&1 &

# Creer et demarrer les 14 noeuds GNS3 (13 conteneurs + MGMT-HOST)
python3 scripts/build_gns3.py --rebuild

# Initialiser les commutateurs L2 et les comptes SSH nominatifs (cle publique locale)
python3 scripts/bootstrap_lab.py

# Deployer les configurations par Ansible via SSH (R-Siege en premier, puis les 4 autres, puis DHCP clients)
python3 outil/main.py deployer
```

## 7. Validation de conformité

```bash
python3 scripts/valider_reseau.py
```

Le script exécute 34 tests (VLANs, baux DHCP, HTTP intranet et DMZ, routage inter-sites, NAT/DNAT, isolation DMZ, cloisonnement Compta/Technique, restriction SSH au réseau d'administration et durcissement `sshd_config`), écrit `build/rapport_validation.txt` et retourne un code non nul au moindre échec.

## 8. Test de reproductibilité (validé le 01/01/2027)

Un clone vierge dans `/tmp/sae502_clean_test` contenant uniquement les fichiers suivis par Git (avec `inventaire/secrets.yml` recréé depuis l'exemple) a permis de reconstruire l'ensemble du réseau et d'obtenir **34/34 tests réussis**.
