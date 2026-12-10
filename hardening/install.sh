#!/usr/bin/env bash
# torswarm'ı SABİT bir commit'ten, digest'e sabitlenmiş havuz imajıyla ve port yayınlamadan kurar (Linux VM).
# Önce REVIEW.md'yi ve klonlanan manager.py ile docker-compose.yml'yi OKU.
#
#   sudo bash install.sh              # yalnızca havuz (önerilen)
#   sudo bash install.sh --dashboard  # havuz + anahtarlı panel (iç ağda)
set -euo pipefail

TORSWARM_REPO="${TORSWARM_REPO:-https://github.com/NebuchOwl/torswarm.git}"
TORSWARM_COMMIT="${TORSWARM_COMMIT:-f4c1d4fbdf2893bba4916aa348e7285fe266bb98}"   # incelenen commit
DEST="${TORSWARM_DEST:-/opt/torswarm}"
KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$DEST/.env"
PROFILE_ARGS=()
[[ "${1:-}" == "--dashboard" ]] && PROFILE_ARGS=(--profile dashboard)

command -v docker >/dev/null || { echo "docker yok"; exit 1; }
command -v python3 >/dev/null || { echo "python3 yok (tools/tor-pool-check.py için)"; exit 1; }

if [[ ! -d "$DEST/.git" ]]; then
  git clone "$TORSWARM_REPO" "$DEST"
fi
git -C "$DEST" fetch --all --quiet
git -C "$DEST" -c advice.detachedHead=false checkout --quiet "$TORSWARM_COMMIT"
echo "[torswarm] commit: $(git -C "$DEST" rev-parse HEAD)"

# Havuz imajını digest'e sabitle (latest asla çalıştırılmaz)
if ! grep -q '^TORSWARM_POOL_IMAGE=.\+@sha256:' "$ENV_FILE" 2>/dev/null; then
  docker pull evait/multitor:latest
  DIGEST="$(docker image inspect --format '{{index .RepoDigests 0}}' evait/multitor:latest)"
  touch "$ENV_FILE"; chmod 600 "$ENV_FILE"
  sed -i '/^TORSWARM_POOL_IMAGE=/d' "$ENV_FILE"
  echo "TORSWARM_POOL_IMAGE=$DIGEST" >> "$ENV_FILE"
  echo "[torswarm] havuz imajı sabitlendi: $DIGEST"
fi
touch "$ENV_FILE"; chmod 600 "$ENV_FILE"
if ! grep -q '^DASHBOARD_API_KEY=.\+' "$ENV_FILE"; then
  echo "DASHBOARD_API_KEY=$(openssl rand -hex 32)" >> "$ENV_FILE"
  echo "[torswarm] DASHBOARD_API_KEY üretildi ($ENV_FILE)."
fi
grep -q '^TOR_INSTANCES=' "$ENV_FILE" || echo "TOR_INSTANCES=5" >> "$ENV_FILE"

cd "$DEST"
docker compose --env-file "$ENV_FILE" -f docker-compose.yml -f "$KIT_DIR/compose/docker-compose.hardened.yml" \
  "${PROFILE_ARGS[@]}" up -d

echo "[torswarm] ayakta. Yayınlanan port olmamalı:"
docker ps --filter name=torswarm --format '  {{.Names}}  ->  {{.Ports}}'

echo "[torswarm] Tor ağına bağlanması bekleniyor, sonra havuz doğrulanıyor..."
for attempt in 1 2 3 4 5; do
  if python3 "$KIT_DIR/tools/tor-pool-check.py" --container torswarm_standalone; then exit 0; fi
  code=$?
  [[ $code -eq 1 ]] && { echo "GÜVENLİK HATASI: havuzu kullanma, REVIEW.md'ye bak."; exit 1; }
  echo "Geçici hata ($attempt/5); 60 sn sonra yeniden."; sleep 60
done
echo "Havuz 5 denemede doğrulanamadı (Tor engelli olabilir: bridges/README.md)."; exit 3
