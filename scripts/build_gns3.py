#!/usr/bin/env python3
"""Construit et demarre la topologie GNS3 Helios Conseil via l'API REST v2.

100 % conteneurs Docker libres (zero dependance dynamips / image proprietaire).
Lit inventaire/reseau.yml comme source unique et exporte gns3/helios_conseil.gns3.
"""
import argparse
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
INVENTAIRE = REPO_ROOT / "inventaire" / "reseau.yml"
OUT_GNS3 = REPO_ROOT / "gns3" / "helios_conseil.gns3"
PROJECT_NAME = "helios_conseil"

POSITIONS = {
    "R-Operateur": (0, -240),
    "R-Siege": (0, -80),
    "SRV-DMZ": (240, -80),
    "R-Agence": (-320, -80),
    "SW-Siege": (0, 80),
    "SW-Agence": (-320, 80),
    "PC-DIR": (-140, 220),
    "PC-COMPTA": (-40, 220),
    "PC-TECH": (60, 220),
    "SRV-INT": (160, 220),
    "PC-ADMIN": (260, 220),
    "MGMT-HOST": (360, 80),
    "PC-AG1": (-400, 220),
    "PC-AG2": (-280, 220),
}

SYMBOLS = {
    "routeur_siege": ":/symbols/router.svg",
    "routeur_agence": ":/symbols/router.svg",
    "routeur_operateur": ":/symbols/router.svg",
    "switch_siege": ":/symbols/ethernet_switch.svg",
    "switch_agence": ":/symbols/ethernet_switch.svg",
    "serveur_interne": ":/symbols/server.svg",
    "serveur_dmz": ":/symbols/server.svg",
    "poste": ":/symbols/docker_guest.svg",
    "poste_admin": ":/symbols/docker_guest.svg",
}


def api(base_url, method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(base_url + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API {method} {path} -> HTTP {exc.code}: {body}") from exc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:3080")
    parser.add_argument("--rebuild", action="store_true", help="Supprime et recree le projet")
    parser.add_argument("--no-start", action="store_true", help="Ne demarre pas les noeuds")
    args = parser.parse_args()

    with open(INVENTAIRE, encoding="utf-8") as f:
        inv = yaml.safe_load(f)

    ver = api(args.url, "GET", "/v2/version")
    print(f"[OK] GNS3 server joignable : {ver.get('version')}")

    projects = api(args.url, "GET", "/v2/projects")
    existing = next((p for p in projects if p["name"] == PROJECT_NAME), None)

    if existing and args.rebuild:
        print(f"[INFO] Suppression du projet existant {existing['project_id']}")
        try:
            api(args.url, "POST", f"/v2/projects/{existing['project_id']}/open")
            api(args.url, "POST", f"/v2/projects/{existing['project_id']}/nodes/stop")
        except RuntimeError:
            pass
        api(args.url, "DELETE", f"/v2/projects/{existing['project_id']}")
        existing = None

    if existing:
        project = existing
        print(f"[INFO] Projet deja present : {project['project_id']} (ajoute --rebuild pour recreer)")
        api(args.url, "POST", f"/v2/projects/{project['project_id']}/open")
    else:
        project = api(args.url, "POST", "/v2/projects", {"name": PROJECT_NAME})
        pid = project["project_id"]
        print(f"[OK] Projet cree : {PROJECT_NAME} ({pid})")

        nodes = {}
        for name, cfg in inv["equipements"].items():
            x, y = POSITIONS.get(name, (0, 0))
            node = api(
                args.url,
                "POST",
                f"/v2/projects/{pid}/nodes",
                {
                    "name": name,
                    "node_type": "docker",
                    "compute_id": "local",
                    "x": x,
                    "y": y,
                    "symbol": SYMBOLS.get(cfg["role"], ":/symbols/docker_guest.svg"),
                    "properties": {
                        "image": cfg["image"],
                        "adapters": cfg["adapters"],
                        "console_type": "telnet",
                        "start_command": "/bin/sh",
                    },
                },
            )
            nodes[name] = node["node_id"]
            print(f"  + noeud {name:12s} ({cfg['image']}, {cfg['adapters']} adaptateurs)")

        # Cablage (sur Docker, adapter_number=i correspond a ethi, port_number=0)
        links = [
            ("R-Siege", 0, 0, "SW-Siege", 0, 0),      # Trunk 802.1Q
            ("PC-DIR", 0, 0, "SW-Siege", 1, 0),       # VLAN 10
            ("PC-COMPTA", 0, 0, "SW-Siege", 2, 0),    # VLAN 20
            ("PC-TECH", 0, 0, "SW-Siege", 3, 0),      # VLAN 30
            ("SRV-INT", 0, 0, "SW-Siege", 4, 0),      # VLAN 40
            ("PC-ADMIN", 0, 0, "SW-Siege", 5, 0),     # VLAN 99
            ("R-Agence", 0, 0, "SW-Agence", 0, 0),    # LAN Agence
            ("PC-AG1", 0, 0, "SW-Agence", 1, 0),      # LAN Agence
            ("PC-AG2", 0, 0, "SW-Agence", 2, 0),      # LAN Agence
            ("R-Siege", 1, 0, "R-Agence", 1, 0),      # Interco Siege-Agence
            ("R-Siege", 2, 0, "SRV-DMZ", 0, 0),       # DMZ isolee
            ("R-Siege", 3, 0, "R-Operateur", 0, 0),   # WAN Operateur
        ]
        for a, aa, ap, b, ba, bp in links:
            api(
                args.url,
                "POST",
                f"/v2/projects/{pid}/links",
                {
                    "nodes": [
                        {"node_id": nodes[a], "adapter_number": aa, "port_number": ap},
                        {"node_id": nodes[b], "adapter_number": ba, "port_number": bp},
                    ]
                },
            )
            print(f"  ~ lien {a}:eth{aa} <-> {b}:eth{ba}")

        # Pont hote Ansible optionnel (active automatiquement si br-helios-adm existe)
        bridge = inv["admin"]["bridge_hote"]
        if Path(f"/sys/class/net/{bridge}").exists():
            cloud = api(
                args.url,
                "POST",
                f"/v2/projects/{pid}/nodes",
                {
                    "name": "MGMT-HOST",
                    "node_type": "cloud",
                    "compute_id": "local",
                    "x": POSITIONS["MGMT-HOST"][0],
                    "y": POSITIONS["MGMT-HOST"][1],
                    "properties": {
                        "ports_mapping": [
                            {"interface": bridge, "name": bridge, "port_number": 0, "type": "ethernet"}
                        ]
                    },
                },
            )
            api(
                args.url,
                "POST",
                f"/v2/projects/{pid}/links",
                {
                    "nodes": [
                        {"node_id": cloud["node_id"], "adapter_number": 0, "port_number": 0},
                        {"node_id": nodes["SW-Siege"], "adapter_number": 6, "port_number": 0},
                    ]
                },
            )
            print(f"  + pont hote MGMT-HOST ({bridge}) <-> SW-Siege:eth6 (VLAN 99)")
        else:
            print(f"  [INFO] Interface hote {bridge} absente : port SW-Siege:eth6 (VLAN 99) reserve.")

    pid = project["project_id"]
    if not args.no_start:
        print("[INFO] Demarrage de tous les noeuds...")
        api(args.url, "POST", f"/v2/projects/{pid}/nodes/start")
        time.sleep(3)

    src_gns3 = Path(project["path"]) / project["filename"]
    if src_gns3.exists():
        OUT_GNS3.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_gns3, OUT_GNS3)
        print(f"[OK] Topologie exportee : {OUT_GNS3}")

    all_nodes = api(args.url, "GET", f"/v2/projects/{pid}/nodes")
    print(f"--- STATUT DES {len(all_nodes)} NOEUDS ---")
    bad = 0
    for n in sorted(all_nodes, key=lambda item: item["name"]):
        st = n.get("status")
        cid = (n.get("properties") or {}).get("container_id") or "-"
        if not args.no_start and st != "started":
            bad += 1
        print(f"  {n['name']:12s} | {st:8s} | docker={cid[:12]}")
    if bad:
        print(f"[WARN] {bad} noeud(s) non demarre(s).")
        sys.exit(1)


if __name__ == "__main__":
    main()
