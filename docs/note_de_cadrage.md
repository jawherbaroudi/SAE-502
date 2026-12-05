# Note de cadrage - SAE 5.02 (Helios Conseil)

## 1. Reformulation du besoin et questions au client
L'objectif est de concevoir et livrer l'infrastructure reseau d'Helios Conseil (siege avec VLANs Direction, Comptabilite, Technique, Serveurs, Administration ; DMZ avec serveur web ; agence distante ; acces operateur) entierement decrite par du code sous GNS3 et pilotee par un outil CLI Python (`generer`, `deployer`, `valider`, `sauvegarder`) couple a YAML, Jinja2 et Ansible.

**Questions pour l'enseignant :**
1. Pour l'interconnexion avec le routeur operateur, un routage statique par defaut convient-il ou attendez-vous un protocole dynamique (BGP/OSPF) ?
2. Concernant le filtrage inter-zones, l'application de regles `iptables` directement sur le routeur du siege repond-elle au cahier des charges ?

## 2. Organisation de l'equipe et roles
- **Jawher Baroudi** (`jawherbaroudi`) — **Scrum Master (Sprint 1)**, coordination, inventaire YAML et outil CLI Python.
- **Adam El Asraoui** (`elasraouidev-ops`) — Referent technique, integration bout-en-bout, templates Jinja2 et playbooks Ansible.
- **Ali Aalam** (`Ali-Aalam`) — Conception et cablage de la topologie GNS3 et schema d'architecture.
- **Massinissa Ketir** (`massinissaketir`) — Suivi Trello, comptes-rendus, tests `pytest`, cahier de recette et documentation.

## 3. Decoupage initial du backlog (epopees E1 a E7)
- **Sprint 1 (en cours) :** `[E1]` Plan d'adressage, schema et topologie GNS3 vierge ; `[E2]` Reseau du siege (VLANs, routage inter-VLAN, DHCP).
- **Sprints suivants :** `[E3]` Agence, interconnexion des sites et NAT ; `[E4]` DMZ, filtrage et SSH nominatif ; `[E5]` Outil Python complet ; `[E6]` Tests unitaires `pytest` et validation ; `[E7]` Gestion des secrets et guide de redeploiement.

## 4. Definition de « termine » (DoD)
Une fonctionnalite est consideree comme terminee uniquement si elle est :
1. **Versionnee** sur le depot GitHub prive avec un message de commit explicite (sans aucun secret en clair).
2. **Testee** (generation sans erreur, tests `pytest` passes et validation fonctionnelle sur GNS3).
3. **Documentee** (variables, commandes et schema mis a jour).
4. **Redeployable** automatiquement depuis le depot seul.

## 5. Impact economique et environnemental
- **Impact economique :** choix exclusif de logiciels et d'images libres et gratuites (`frrouting/frr`, `alpine`, Python, Ansible, GNS3), evitant tout cout de licence proprietaire (Cisco/Juniper).
- **Impact environnemental :** l'utilisation de conteneurs Docker legers (`alpine` et `frr`, quelques dizaines de Mo) a la place de machines virtuelles completes reduit fortement la consommation de RAM, de CPU et d'energie sur le poste hote.
