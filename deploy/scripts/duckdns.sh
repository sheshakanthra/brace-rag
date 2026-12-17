#!/usr/bin/env bash
# Keep the DuckDNS name pointed at this VM's public IP (docs/10 §5 step 5). Runs on the VM from cron:
#   */5 * * * * $HOME/brace/deploy/scripts/duckdns.sh >/dev/null 2>&1
# Reads DUCKDNS_SUBDOMAIN and DUCKDNS_TOKEN from deploy/.env. The token is never printed or logged.
set -euo pipefail

cd "$(dirname "$0")/../.."
sub="$(grep -E '^DUCKDNS_SUBDOMAIN=' deploy/.env | cut -d= -f2- | sed 's/[[:space:]]*#.*//; s/[[:space:]]*$//')"
token="$(grep -E '^DUCKDNS_TOKEN=' deploy/.env | cut -d= -f2- | sed 's/[[:space:]]*#.*//; s/[[:space:]]*$//')"
[ -n "$sub" ] && [ -n "$token" ] || { echo "set DUCKDNS_SUBDOMAIN and DUCKDNS_TOKEN in deploy/.env" >&2; exit 1; }

# An empty ip= lets DuckDNS use the address the request comes from. The token goes in a header file
# read by curl (-K), so it never shows up in the process list.
config="$(mktemp)"
trap 'rm -f "$config"' EXIT
chmod 600 "$config"
printf 'url = "https://www.duckdns.org/update?domains=%s&token=%s&ip="\n' "$sub" "$token" >"$config"
answer="$(curl -fsS --max-time 20 -K "$config")"
mkdir -p var
echo "$(date -u +%FT%TZ) $answer" >>var/duckdns.log
[ "$answer" = OK ]
