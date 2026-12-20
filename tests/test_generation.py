"""Tests de conformité du plan d'adressage (inventaire/reseau.yml).

Lancer depuis la racine du dépôt :  pytest
"""
import ipaddress
from pathlib import Path

import pytest
import yaml

# Chemin du fichier YAML, calculé à partir de l'emplacement de ce test
FICHIER = Path(__file__).resolve().parent.parent / "inventaire" / "reseau.yml"


@pytest.fixture(scope="module")
def vlans():
    """Charge la liste des VLANs depuis le YAML."""
    with open(FICHIER, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["vlans"]


def test_les_5_vlans_du_siege_existent(vlans):
    noms = {v["nom"] for v in vlans}
    attendus = {"direction", "comptabilite", "technique", "serveurs", "administration"}
    assert attendus <= noms, f"VLAN manquant : {attendus - noms}"


def test_pas_de_doublon_id_vlan(vlans):
    ids = [v["id"] for v in vlans]
    assert len(ids) == len(set(ids)), f"ID de VLAN en double : {ids}"


def test_pas_de_doublon_reseau(vlans):
    reseaux = [v["reseau"] for v in vlans]
    assert len(reseaux) == len(set(reseaux)), f"Réseau en double : {reseaux}"


def test_reseaux_ne_se_chevauchent_pas(vlans):
    reseaux = [ipaddress.ip_network(v["reseau"]) for v in vlans]
    for i, a in enumerate(reseaux):
        for b in reseaux[i + 1:]:
            assert not a.overlaps(b), f"{a} chevauche {b}"


def test_pas_de_doublon_passerelle(vlans):
    passerelles = [v["passerelle"] for v in vlans]
    assert len(passerelles) == len(set(passerelles)), f"Passerelle en double : {passerelles}"


def test_passerelle_dans_son_reseau(vlans):
    for v in vlans:
        reseau = ipaddress.ip_network(v["reseau"])
        gw = ipaddress.ip_address(v["passerelle"])
        assert gw in reseau, f"VLAN {v['nom']} : passerelle {gw} hors de {reseau}"


def test_plage_dhcp_valide(vlans):
    for v in vlans:
        if "dhcp_debut" not in v:
            continue  # pas de DHCP sur ce VLAN (ex. serveurs, administration)
        reseau = ipaddress.ip_network(v["reseau"])
        debut = ipaddress.ip_address(v["dhcp_debut"])
        fin = ipaddress.ip_address(v["dhcp_fin"])
        gw = ipaddress.ip_address(v["passerelle"])
        assert debut in reseau and fin in reseau, f"VLAN {v['nom']} : plage DHCP hors du réseau"
        assert debut <= fin, f"VLAN {v['nom']} : début DHCP après la fin"
        assert not (debut <= gw <= fin), f"VLAN {v['nom']} : la passerelle est dans la plage DHCP"
