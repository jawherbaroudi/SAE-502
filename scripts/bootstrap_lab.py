#!/usr/bin/env python3
"""Initialise le socle L2 et l'acces SSH nominatif par cle (sans secret en dur).

Usage :
  python3 scripts/bootstrap_lab.py                # bootstrap complet avant Ansible
  python3 scripts/bootstrap_lab.py --clients-dhcp # baux DHCP des postes clients
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
INVENTAIRE = REPO_ROOT / "inventaire" / "reseau.yml"
SECRETS = REPO_ROOT / "inventaire" / "secrets.yml"
BUILD_DIR = REPO_ROOT / "build"
PROJECT_NAME = "helios_conseil"


def get_nodes(base_url):
    projects = json.loads(urllib.request.urlopen(f"{base_url}/v2/projects", timeout=15).read())
    pid = next(p["project_id"] for p in projects if p["name"] == PROJECT_NAME)
    nodes = json.loads(urllib.request.urlopen(f"{base_url}/v2/projects/{pid}/nodes", timeout=15).read())
    return {n["name"]: n["properties"]["container_id"] for n in nodes if (n.get("properties") or {}).get("container_id")}


def dexec(cid, cmd):
    res = subprocess.run(["docker", "exec", cid, "sh", "-c", cmd], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"docker exec {cid[:12]} failed: {res.stderr.strip() or res.stdout.strip()}")
    return res.stdout.strip()


def dcopy_and_run(cid, local_file, remote_path):
    subprocess.run(["docker", "cp", str(local_file), f"{cid}:{remote_path}"], check=True)
    dexec(cid, f"chmod +x {remote_path} && sh {remote_path}")


def load_pubkey():
    pub_path = Path.home() / ".ssh" / "id_ed25519.pub"
    if SECRETS.exists():
        sec = yaml.safe_load(SECRETS.read_text(encoding="utf-8")) or {}
        if sec.get("ansible_ssh_public_key_file"):
            pub_path = Path(sec["ansible_ssh_public_key_file"]).expanduser()
    if not pub_path.exists():
        raise FileNotFoundError(f"Cle publique SSH introuvable : {pub_path}")
    return pub_path.read_text(encoding="utf-8").strip()


def setup_ssh_node(cid, users, pubkey, net_cmds):
    user_lines = []
    for u in users:
        user_lines.append(
            f"id {u} >/dev/null 2>&1 || useradd -m -s /bin/sh {u}\n"
            f"usermod -p '*' {u}\n"
            f"mkdir -p /home/{u}/.ssh\n"
            f"printf '%s\\n' '{pubkey}' > /home/{u}/.ssh/authorized_keys\n"
            f"chown -R {u}:{u} /home/{u}/.ssh\n"
            f"chmod 700 /home/{u}/.ssh && chmod 600 /home/{u}/.ssh/authorized_keys\n"
            f"echo '{u} ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/{u}\n"
            f"chmod 440 /etc/sudoers.d/{u}"
        )
    script = f"""set -eu
mkdir -p /run/sshd /etc/sudoers.d
chmod 750 /etc/sudoers.d
{chr(10).join(net_cmds)}
{chr(10).join(user_lines)}
[ -f /etc/ssh/ssh_host_ed25519_key ] || ssh-keygen -A >/dev/null
cat <<'SSHD' > /etc/ssh/sshd_config
Port 22
Protocol 2
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
PermitEmptyPasswords no
X11Forwarding no
AllowUsers {' '.join(users)}
PidFile /run/sshd.pid
SSHD
/usr/sbin/sshd -t
if [ -f /run/sshd.pid ] && kill -0 "$(cat /run/sshd.pid)" 2>/dev/null; then
  kill -HUP "$(cat /run/sshd.pid)"
else
  /usr/sbin/sshd
fi
"""
    dexec(cid, script)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:3080")
    parser.add_argument("--clients-dhcp", action="store_true")
    args = parser.parse_args()

    inv = yaml.safe_load(INVENTAIRE.read_text(encoding="utf-8"))
    cids = get_nodes(args.url)

    if args.clients_dhcp:
        for name in ("PC-DIR", "PC-COMPTA", "PC-TECH", "PC-AG1", "PC-AG2"):
            cid = cids[name]
            out = dexec(cid, "ip link set eth0 up && ip addr flush dev eth0 && udhcpc -i eth0 -n -q -t 5 -T 2 >/dev/null && ip -4 -o addr show dev eth0 | awk '{print $4}'")
            print(f"[OK] {name:10s} DHCP -> {out}")
        pc_adm = inv["equipements"]["PC-ADMIN"]
        dexec(
            cids["PC-ADMIN"],
            f"ip link set eth0 up && ip addr replace {pc_adm['ip']}/{pc_adm['prefix']} dev eth0 && ip route replace default via {pc_adm['passerelle']} dev eth0",
        )
        print(f"[OK] {'PC-ADMIN':10s} fixe -> {pc_adm['ip']}/{pc_adm['prefix']}")
        return

    users = inv["admin"]["utilisateurs_nominatifs"]
    pubkey = load_pubkey()

    # 1. Commutateurs L2 depuis les configs generees
    for sw, fname in (("SW-Siege", "switch_siege"), ("SW-Agence", "switch_agence")):
        dcopy_and_run(cids[sw], BUILD_DIR / fname, "/tmp/apply_switch.sh")
        print(f"[OK] Commutateur {sw} initialise")

    # 2. Reseau minimal + comptes nominatifs SSH sur les 5 equipements geres
    rs_net = [
        "sysctl -w net.ipv4.ip_forward=1 >/dev/null",
        "ip link set eth0 up; ip link set eth1 up; ip link set eth2 up; ip link set eth3 up",
        "ip link add link eth0 name eth0.40 type vlan id 40 2>/dev/null || true",
        "ip link add link eth0 name eth0.99 type vlan id 99 2>/dev/null || true",
        "ip addr replace 10.10.40.1/24 dev eth0.40 && ip link set eth0.40 up",
        "ip addr replace 10.10.99.1/24 dev eth0.99 && ip link set eth0.99 up",
        "ip addr replace 10.255.0.1/30 dev eth1",
        "ip addr replace 172.16.50.1/24 dev eth2",
        "ip addr replace 203.0.113.2/30 dev eth3",
        "ip route replace 10.20.10.0/24 via 10.255.0.2 dev eth1",
        "ip route replace default via 203.0.113.1 dev eth3",
        "iptables -t nat -F POSTROUTING",
        "iptables -t nat -A POSTROUTING -o eth3 -s 10.0.0.0/8 -j MASQUERADE",
    ]
    ra_net = [
        "sysctl -w net.ipv4.ip_forward=1 >/dev/null",
        "ip link set eth0 up; ip link set eth1 up",
        "ip addr replace 10.255.0.2/30 dev eth1",
        "ip route replace default via 10.255.0.1 dev eth1",
    ]
    ro_net = [
        "ip link set eth0 up",
        "ip addr replace 203.0.113.1/30 dev eth0",
    ]
    dmz_net = [
        "ip link set eth0 up",
        "ip addr replace 172.16.50.10/24 dev eth0",
        "ip route replace default via 172.16.50.1 dev eth0",
    ]
    int_net = [
        "ip link set eth0 up",
        "ip addr replace 10.10.40.10/24 dev eth0",
        "ip route replace default via 10.10.40.1 dev eth0",
    ]

    for name, cmds in (
        ("R-Siege", rs_net),
        ("R-Agence", ra_net),
        ("R-Operateur", ro_net),
        ("SRV-DMZ", dmz_net),
        ("SRV-INT", int_net),
    ):
        setup_ssh_node(cids[name], users, pubkey, cmds)
        print(f"[OK] SSH nominatif pret sur {name}")


if __name__ == "__main__":
    main()
