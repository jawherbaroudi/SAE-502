# SAÉ 5.02 — Réseau « as code » (Helios Conseil)

Infrastructure réseau complète pour Helios Conseil (siège, agence, DMZ, accès opérateur) émulée sous GNS3 en 100 % conteneurs Docker libres, générée via YAML/Jinja2 et déployée par Ansible en SSH nominatif depuis un réseau d'administration dédié (VLAN 99).

## Équipe et répartition

| Membre | GitHub | Rôle principal |
| :--- | :--- | :--- |
| Jawher Baroudi | `jawherbaroudi` | Scrum Master (Sprint 1), inventaire YAML, outil CLI Python (`outil/`) |
| Adam El Asraoui | `elasraouidev-ops` | Référent technique, templates Jinja2 (`templates/`), déploiement Ansible (`playbooks/`), Dockerfiles, topologie GNS3 scriptée et validation réseau |
| Ali Aalam | `Ali-Aalam` | Conception maquette GNS3 et schéma d'architecture (`docs/schema_reseau.png`) |
| Massinissa Ketir | `massinissaketir` | Trello, comptes rendus, tests `pytest`, cahier de recette et documentation |

## Architecture et plan d'adressage

La source unique de vérité est `inventaire/reseau.yml` (les 5 VLANs initiaux du siège sont conservés tels quels ; les zones complémentaires sont ajoutées sans chevauchement).

| Zone / VLAN | Réseau | Passerelle | DHCP / Hôtes clés |
| :--- | :--- | :--- | :--- |
| VLAN 10 — Direction | `10.10.10.0/24` | `10.10.10.1` | DHCP `.10`–`.100` (`PC-DIR`) |
| VLAN 20 — Comptabilité | `10.10.20.0/24` | `10.10.20.1` | DHCP `.10`–`.100` (`PC-COMPTA`) |
| VLAN 30 — Technique | `10.10.30.0/24` | `10.10.30.1` | DHCP `.10`–`.100` (`PC-TECH`) |
| VLAN 40 — Serveurs internes | `10.10.40.0/24` | `10.10.40.1` | `SRV-INT` = `10.10.40.10` (HTTP intranet) |
| VLAN 99 — Administration | `10.10.99.0/24` | `10.10.99.1` | `PC-ADMIN` = `10.10.99.10`, hôte Ansible = `10.10.99.254` |
| DMZ (isolée) | `172.16.50.0/24` | `172.16.50.1` | `SRV-DMZ` = `172.16.50.10` (HTTP public via DNAT) |
| Agence | `10.20.10.0/24` | `10.20.10.1` | DHCP `.10`–`.100` (`PC-AG1`, `PC-AG2`) |
| Interconnexion Siège ↔ Agence | `10.255.0.0/30` | — | `R-Siege` = `.1`, `R-Agence` = `.2` |
| Lien Siège ↔ Opérateur (RFC 5737) | `203.0.113.0/30` | — | `R-Operateur` = `.1` (loopback `203.0.113.10/32`), `R-Siege` = `.2` |

Choix techniques retenus :
- Routage statique entre siège, agence et opérateur (suffisant en formation initiale Annexe A, déterministe et léger ; `FRRouting` évoqué dans la note de cadrage initiale n'a pas été nécessaire).
- Commutateurs `SW-Siege` et `SW-Agence` réalisés en conteneurs Docker Linux bridge (`vlan_filtering 1`) pour éviter toute dépendance à `dynamips` (absent de Fedora 45) ou à des images propriétaires.
- Filtrage inter-zones `iptables` sur `R-Siege` (politique par défaut `DROP`, isolation stricte de la DMZ vers `10.0.0.0/8`, cloisonnement Direction/Compta/Technique, NAT `MASQUERADE` sortant et DNAT TCP 80 vers `SRV-DMZ`).
- Administration SSH uniquement par clés publiques et comptes nominatifs (`adam`, `jawher`, `ali`, `massinissa`), `PermitRootLogin no`, `PasswordAuthentication no`.

## Images utilisées (conformes Annexe C)

Aucune image lourde ni image propriétaire n'est stockée dans le dépôt. Les 3 images sont reconstruites localement depuis `docker/`.

| Image locale | Base | Source officielle | Licence | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| `helios-router:3.25` | `alpine:3.25` (3.25.1) | Docker Hub officiel (`library/alpine`) | Libre (MIT / GPL / ISC) | Routeurs et switches L2 VLAN-aware |
| `helios-host:3.25` | `alpine:3.25` (3.25.1) | Docker Hub officiel (`library/alpine`) | Libre (MIT / GPL / ISC) | Postes clients et `PC-ADMIN` |
| `helios-dmz:3.25` | `alpine:3.25` (3.25.1) | Docker Hub officiel (`library/alpine`) | Libre (MIT / GPL / ISC) | `SRV-DMZ` et `SRV-INT` (`nginx`) |

## Commandes principales

```bash
# Tests unitaires du plan d'adressage
python3 -m pytest -v

# Generation des 7 scripts de configuration dans build/
python3 outil/main.py generer

# Deploiement Ansible par SSH nominatif (VLAN 99)
python3 outil/main.py deployer

# Sauvegarde horodatee des fichiers generes
python3 outil/main.py sauvegarder

# Validation reelle reseau et securite (34 tests, code retour non nul si echec)
python3 scripts/valider_reseau.py
```

## Gestion des secrets

Aucun mot de passe, clé privée ni jeton ne figure dans le dépôt ni dans l'historique Git. Le fichier `inventaire/secrets.yml.example` fournit la structure attendue ; la copie locale `inventaire/secrets.yml` est ignorée par `.gitignore`.

## Guide de redéploiement

La procédure complète depuis un clone vierge (Linux natif et note Windows/WSL2/GNS3 VM) est détaillée dans [`docs/guide_redeploiement.md`](docs/guide_redeploiement.md).

## État et points restants (coordination équipe)

- `outil/valider.py` et `outil/main.py` : `valider` reste à relier à `outil/main.py` (en s'appuyant sur `scripts/valider_reseau.py`), et `sauvegarder` copie actuellement `build/` plutôt que les configurations actives des équipements.
- `docs/schema_reseau.png` et cahier de recette (R06 : le ping Compta → Technique est désormais volontairement bloqué par le filtrage E4) sont à aligner côté Ali et Massinissa.
- La note de cadrage initiale (`docs/note_de_cadrage.md`) mentionne encore un dépôt privé, remplacé depuis par la consigne d'un dépôt public.
