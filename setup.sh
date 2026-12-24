#!/usr/bin/env bash
# Instalasi di VPS Linux x86_64/ARM64 (prasyarat dipasang otomatis)
set -e
cd "$(dirname "$(readlink -f "$0")")"
# Pasang prasyarat otomatis (server Ubuntu/Debian/Oracle Linux yang masih kosong).
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
if ! command -v curl >/dev/null || ! command -v unzip >/dev/null || ! python3 -c 'import venv,ensurepip' 2>/dev/null; then
  if command -v apt-get >/dev/null; then
    $SUDO apt-get update -y
    $SUDO apt-get install -y python3 python3-venv python3-pip curl unzip ca-certificates
  elif command -v dnf >/dev/null; then
    $SUDO dnf install -y python3 python3-pip curl unzip tar
  else
    echo "Pasang dulu: python3 (dengan venv), curl, unzip"; exit 1
  fi
fi
python3 -c 'import sys;sys.exit(sys.version_info<(3,10))' || { echo "Butuh Python 3.10+ (pakai Ubuntu 22.04 atau lebih baru)"; exit 1; }

# Node 20+: kalau belum ada, unduh versi resmi ke .tools/node (tidak mengubah sistem).
export PATH="$PWD/.tools/node/bin:$PATH"
if ! node -e 'process.exit(+process.versions.node.split(".")[0]<20)' 2>/dev/null; then
  case "$(uname -m)" in x86_64) narch=x64 ;; aarch64|arm64) narch=arm64 ;; *) echo "Arsitektur tidak didukung"; exit 1 ;; esac
  nfile="node-v22.12.0-linux-$narch.tar.gz"
  curl -fL -o "/tmp/$nfile" "https://nodejs.org/dist/v22.12.0/$nfile"
  curl -fsL https://nodejs.org/dist/v22.12.0/SHASUMS256.txt | grep " $nfile\$" | (cd /tmp && sha256sum -c -)
  mkdir -p .tools/node && tar -xzf "/tmp/$nfile" -C .tools/node --strip-components=1
fi

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm install --legacy-peer-deps
mkdir -p .tools/lune-0.10.5
case "$(uname -m)" in
  x86_64) arch=x86_64 ;;
  aarch64|arm64) arch=aarch64 ;;
  *) echo "Arsitektur $(uname -m) tidak didukung"; exit 1 ;;
esac
curl -fL -o /tmp/lune.zip "https://github.com/lune-org/lune/releases/download/v0.10.5/lune-0.10.5-linux-$arch.zip"
unzip -oq /tmp/lune.zip -d .tools/lune-0.10.5
chmod +x .tools/lune-0.10.5/lune run.sh scripts/status.sh
if [ ! -f .env ]; then
  pass=$(python3 -c 'import secrets;print(secrets.token_urlsafe(12))')
  printf 'DISCORD_TOKEN=""\nPANEL_PASSWORD="%s"\n' "$pass" > .env
  chmod 600 .env
  echo "Password panel: $pass"
fi
echo "Selesai. Jalankan: ./run.sh  (panel di port 3000)"

# ./setup.sh --service : pasang layanan systemd (hidup otomatis setelah reboot/crash).
if [ "${1:-}" = "--service" ]; then
  dir=$(pwd)
  user=${SUDO_USER:-$(id -un)}
  sed -e "s|/usr/bin/env node|$(command -v node)|" -e "s|GANTI_USER|$user|" -e "s|/GANTI/PATH/bot|$dir|" deploy/bot.service | sudo tee /etc/systemd/system/kenv1-bot.service >/dev/null
  sudo systemctl daemon-reload
  sudo systemctl enable --now kenv1-bot
  echo "Layanan aktif. Cek: systemctl status kenv1-bot"
  echo "Isi DISCORD_TOKEN di $dir/.env, lalu: sudo systemctl restart kenv1-bot"
fi
