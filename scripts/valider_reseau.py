#!/usr/bin/env python3
"""Execute les tests reels de conformite reseau et securite sur la maquette GNS3.

Genere build/rapport_validation.txt et retourne un code non nul si un test echoue.
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RAPPORT = REPO_ROOT / "build" / "rapport_validation.txt"
PROJECT_NAME = "helios_conseil"
BASE_URL = "http://127.0.0.1:3080"


def get_nodes():
    projects = json.loads(urllib.request.urlopen(f"{BASE_URL}/v2/projects", timeout=15).read())
    pid = next(p["project_id"] for p in projects if p["name"] == PROJECT_NAME)
    nodes = json.loads(urllib.request.urlopen(f"{BASE_URL}/v2/projects/{pid}/nodes", timeout=15).read())
    return {n["name"]: n["properties"]["container_id"] for n in nodes if (n.get("properties") or {}).get("container_id")}


def dexec(cid, cmd, timeout=8):
    res = subprocess.run(["docker", "exec", cid, "sh", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    return res.returncode == 0, (res.stdout + res.stderr).strip()


def tcp_check(ip, port):
    return f"python3 -c \"import socket; s=socket.create_connection(('{ip}', {port}), 2); s.close()\""


def main():
    cids = get_nodes()
    def get_ip(name):
        ok, out = dexec(cids[name], "ip -4 -o addr show dev eth0 | awk '{print $4}' | cut -d/ -f1")
        return out if ok and out else ""

    ip_dir = get_ip("PC-DIR")
    ip_compta = get_ip("PC-COMPTA")
    ip_tech = get_ip("PC-TECH")
    ip_ag1 = get_ip("PC-AG1")
    ip_ag2 = get_ip("PC-AG2")

    tests = [
        # VLANs & DHCP
        ("R-Siege VLAN 10/20/30/40/99 UP", "R-Siege", "for v in 10 20 30 40 99; do ip link show eth0.$v >/dev/null || exit 1; done", True),
        ("DHCP PC-DIR dans 10.10.10.0/24", "PC-DIR", "ip -4 addr show eth0 | grep -q '10\\.10\\.10\\.'", True),
        ("DHCP PC-COMPTA dans 10.10.20.0/24", "PC-COMPTA", "ip -4 addr show eth0 | grep -q '10\\.10\\.20\\.'", True),
        ("DHCP PC-TECH dans 10.10.30.0/24", "PC-TECH", "ip -4 addr show eth0 | grep -q '10\\.10\\.30\\.'", True),
        ("DHCP PC-AG1 dans 10.20.10.0/24", "PC-AG1", "ip -4 addr show eth0 | grep -q '10\\.20\\.10\\.'", True),
        ("DHCP PC-AG2 dans 10.20.10.0/24", "PC-AG2", "ip -4 addr show eth0 | grep -q '10\\.20\\.10\\.'", True),
        # Flux autorises
        ("PC-DIR -> SRV-INT HTTP", "PC-DIR", "curl -sf --max-time 3 http://10.10.40.10 | grep -q 'Intranet'", True),
        ("PC-COMPTA -> SRV-INT HTTP", "PC-COMPTA", "curl -sf --max-time 3 http://10.10.40.10 | grep -q 'Intranet'", True),
        ("PC-TECH -> SRV-INT HTTP", "PC-TECH", "curl -sf --max-time 3 http://10.10.40.10 | grep -q 'Intranet'", True),
        ("PC-AG1 -> SRV-INT HTTP", "PC-AG1", "curl -sf --max-time 3 http://10.10.40.10 | grep -q 'Intranet'", True),
        ("PC-DIR -> SRV-DMZ HTTP", "PC-DIR", "curl -sf --max-time 3 http://172.16.50.10 | grep -q 'DMZ'", True),
        ("PC-COMPTA -> SRV-DMZ HTTP", "PC-COMPTA", "curl -sf --max-time 3 http://172.16.50.10 | grep -q 'DMZ'", True),
        ("PC-DIR -> PC-AG1 ping (inter-sites)", "PC-DIR", f"ping -c 1 -W 2 {ip_ag1}", True),
        ("PC-DIR -> Internet 203.0.113.10 (NAT)", "PC-DIR", "ping -c 1 -W 2 203.0.113.10", True),
        ("R-Operateur -> DNAT HTTP 203.0.113.2", "R-Operateur", "curl -sf --max-time 3 http://203.0.113.2 | grep -q 'DMZ'", True),
        ("PC-ADMIN -> R-Siege SSH 22", "PC-ADMIN", tcp_check("10.10.99.1", 22), True),
        ("PC-ADMIN -> R-Agence SSH 22", "PC-ADMIN", tcp_check("10.255.0.2", 22), True),
        ("PC-ADMIN -> R-Operateur SSH 22", "PC-ADMIN", tcp_check("203.0.113.1", 22), True),
        ("PC-ADMIN -> SRV-DMZ SSH 22", "PC-ADMIN", tcp_check("172.16.50.10", 22), True),
        ("PC-ADMIN -> SRV-INT SSH 22", "PC-ADMIN", tcp_check("10.10.40.10", 22), True),
        # Flux bloques (pare-feu & isolation)
        ("DMZ -> SRV-INT ping BLOQUE", "SRV-DMZ", "ping -c 1 -W 2 10.10.40.10", False),
        ("DMZ -> SRV-INT HTTP BLOQUE", "SRV-DMZ", "curl -sf --max-time 2 http://10.10.40.10", False),
        ("DMZ -> PC-DIR ping BLOQUE", "SRV-DMZ", f"ping -c 1 -W 2 {ip_dir}", False),
        ("DMZ -> R-Siege SSH 22 BLOQUE", "SRV-DMZ", tcp_check("172.16.50.1", 22), False),
        ("PC-COMPTA -> PC-TECH ping BLOQUE", "PC-COMPTA", f"ping -c 1 -W 2 {ip_tech}", False),
        ("PC-COMPTA -> R-Siege SSH 22 BLOQUE", "PC-COMPTA", tcp_check("10.10.20.1", 22), False),
        ("PC-COMPTA -> Internet ICMP BLOQUE", "PC-COMPTA", "ping -c 1 -W 2 203.0.113.10", False),
        ("PC-DIR -> R-Siege SSH 22 BLOQUE", "PC-DIR", tcp_check("10.10.10.1", 22), False),
        ("PC-AG1 -> R-Agence SSH 22 BLOQUE", "PC-AG1", tcp_check("10.20.10.1", 22), False),
    ]

    # Durcissement SSH (pas de root, pas de mot de passe)
    for node in ("R-Siege", "R-Agence", "R-Operateur", "SRV-DMZ", "SRV-INT"):
        tests.append(
            (
                f"SSH durci sur {node}",
                node,
                "grep -q '^PermitRootLogin no$' /etc/ssh/sshd_config && grep -q '^PasswordAuthentication no$' /etc/ssh/sshd_config",
                True,
            )
        )

    lines = [f"Rapport de validation reseau Helios Conseil ({len(tests)} tests)", "=" * 72]
    lines.append(f"IPs DHCP observees : DIR={ip_dir} COMPTA={ip_compta} TECH={ip_tech} AG1={ip_ag1} AG2={ip_ag2}")
    lines.append("-" * 72)
    failed = 0
    for label, node, cmd, expected_ok in tests:
        ok, _ = dexec(cids[node], cmd)
        passed = (ok == expected_ok)
        if not passed:
            failed += 1
        attendu = "PASS" if expected_ok else "BLOCK"
        statut = "OK" if passed else "ECHEC"
        line = f"[{statut:5s}] (attendu {attendu:5s}) {label}"
        lines.append(line)
        print(line)

    lines.append("=" * 72)
    summary = f"Total : {len(tests) - failed}/{len(tests)} reussis, {failed} echec(s)"
    lines.append(summary)
    print(summary)

    RAPPORT.parent.mkdir(parents=True, exist_ok=True)
    RAPPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[INFO] Rapport ecrit : {RAPPORT}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
