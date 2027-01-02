# Note de cadrage — SAÉ 5.02 : Réseau « as code » (Helios Conseil)

**Groupe :** TDA - TP1  
**Dépôt GitHub :** https://github.com/jawherbaroudi/SAE-502  
**Tableau Trello :** https://trello.com/invite/b/6b01d8faebcd32f7fcdd7544/ATTI95fcd65cb56e95e067ec0ec2e1019eff0052080B/sae-502-helios-conseil

---

## 1. Reformulation du besoin et questions à l'enseignant
L'objectif est de concevoir, automatiser et valider l'infrastructure réseau d'Helios Conseil (siège avec VLANs Direction, Comptabilité, Technique, Serveurs et Administration ; DMZ hébergeant un serveur web ; agence distante ; accès opérateur) sous GNS3. L'ensemble de la configuration et du déploiement doit être piloté par du code (YAML, Jinja2, Ansible) via un outil CLI Python (`generer`, `deployer`, `valider`, `sauvegarder`), permettant de reconstruire le réseau à l'identique depuis le dépôt seul, sans aucun secret en clair.

**Questions posées à l'enseignant :**
- **Interconnexion opérateur :** un routage statique par défaut suffit-il ou attendez-vous un protocole dynamique (BGP ou OSPF) ?
- **Filtrage inter-zones :** la mise en place de règles `iptables` directement sur le routeur du siège répond-elle au cahier des charges ?

## 2. Équipe et répartition initiale des rôles
- **Jawher Baroudi** (`jawherbaroudi`) : Scrum Master (Sprint 1, rôle tournant), coordination, modélisation de l'inventaire YAML et développement de l'outil CLI Python.
- **Adam El Asraoui** (`elasraouidev-ops`) : référent technique, intégration de bout en bout, rédaction des templates Jinja2 et playbooks Ansible.
- **Ali Aalam** (`Ali-Aalam`) : conception et câblage de la maquette réseau sous GNS3 et réalisation du schéma d'architecture.
- **Massinissa Ketir** (`massinissaketir`) : suivi du tableau Trello, comptes-rendus de réunion, tests unitaires (`pytest`), cahier de recette et documentation.

## 3. Découpage initial du backlog (Épopées E1 à E7)
- **Sprint 1 (en cours) :** `[E1]` Plan d'adressage, schéma et topologie GNS3 vierge ; `[E2]` Réseau du siège (VLANs, routage inter-VLAN, DHCP).
- **Sprints suivants :** `[E3]` Agence, interconnexion des sites et NAT ; `[E4]` DMZ, filtrage entre zones et SSH nominatif ; `[E5]` Outil Python complet (`generer`, `deployer`, `valider`, `sauvegarder`) ; `[E6]` Tests automatisés `pytest` et validation réseau ; `[E7]` Sécurité des secrets et guide de redéploiement.

## 4. Définition de « terminé » (Definition of Done)
Une tâche est considérée comme terminée uniquement si elle est :
- **Versionnée** sur le dépôt GitHub public avec un message de commit explicite (aucun secret en clair).
- **Testée** (génération sans erreur, tests `pytest` validés et vérification fonctionnelle sous GNS3).
- **Documentée** (plan d'adressage, commandes et guides à jour).
- **Redéployable** automatiquement depuis le dépôt seul.

## 5. Impact économique et environnemental
- **Impact économique :** utilisation exclusive d'outils et d'images libres et gratuits (GNS3, Python, Ansible, conteneurs FRRouting et Alpine/Debian), supprimant tout coût de licence propriétaire.
- **Impact environnemental :** le recours à des conteneurs légers (quelques dizaines de Mo) plutôt qu'à des machines virtuelles complètes réduit fortement l'empreinte mémoire (RAM), la charge CPU et la consommation énergétique sur les postes de travail.
