#!/usr/bin/env bash
set -euo pipefail

BRIDGE="br-helios-adm"
HOST_IP="10.10.99.254/24"
GW="10.10.99.1"

if ! ip link show "$BRIDGE" >/dev/null 2>&1; then
  ip link add name "$BRIDGE" type bridge
fi
ip addr replace "$HOST_IP" dev "$BRIDGE"
ip link set "$BRIDGE" up

# Routes vers les equipements geres derriere R-Siege
ip route replace 10.10.40.0/24 via "$GW" dev "$BRIDGE"
ip route replace 10.255.0.0/30 via "$GW" dev "$BRIDGE"
ip route replace 172.16.50.0/24 via "$GW" dev "$BRIDGE"
ip route replace 203.0.113.0/30 via "$GW" dev "$BRIDGE"

echo "[OK] Bridge $BRIDGE ($HOST_IP) et routes admin prets"
