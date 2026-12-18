#!/usr/bin/env bash
# Установка/обновление приложения без Docker. Запускать от root:
#   sudo bash deploy/install-app.sh
# Скрипт НЕ настраивает DNS/TLS/nginx и НЕ запускает nginx. См. DEPLOY.md.
set -euo pipefail
if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  echo "Нужен root: sudo bash deploy/install-app.sh" >&2
  exit 1
fi
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP=/opt/lapki-astro
USER=lapki
ENV_FILE=/etc/lapki-astro.env

command -v python3 >/dev/null || { echo "Нет python3" >&2; exit 1; }
if ! python3 -m venv --help >/dev/null 2>&1; then
  apt-get update
  apt-get install -y python3-venv python3-pip
fi
if ! ldconfig -p 2>/dev/null | grep -q 'libcairo\.so'; then
  apt-get update
  apt-get install -y libcairo2
fi

id -u "$USER" >/dev/null 2>&1 || useradd --system --create-home --home-dir "$APP" --shell /usr/sbin/nologin "$USER"
install -d -o "$USER" -g "$USER" -m 750 "$APP" "$APP/data"

# Код и статика (data/ и .venv не трогаем)
install -o "$USER" -g "$USER" -d "$APP/api" "$APP/assets" "$APP/tools" "$APP/tests" "$APP/deploy"
cp -a "$SRC/api/." "$APP/api/"
cp -a "$SRC/assets/." "$APP/assets/"
cp -a "$SRC/tools/." "$APP/tools/"
cp -a "$SRC/tests/." "$APP/tests/"
cp -a "$SRC/deploy/." "$APP/deploy/"
install -o "$USER" -g "$USER" -m 644 "$SRC/index.html" "$APP/index.html"
install -o "$USER" -g "$USER" -m 644 "$SRC/requirements.txt" "$APP/requirements.txt"
install -o "$USER" -g "$USER" -m 644 "$SRC/README.md" "$APP/README.md" 2>/dev/null || true
install -o "$USER" -g "$USER" -m 644 "$SRC/DEPLOY.md" "$APP/DEPLOY.md" 2>/dev/null || true
install -o "$USER" -g "$USER" -m 644 "$SRC/THIRD_PARTY_NOTICES.md" "$APP/THIRD_PARTY_NOTICES.md" 2>/dev/null || true
chown -R "$USER:$USER" "$APP/api" "$APP/assets" "$APP/tools" "$APP/tests" "$APP/deploy"

if [[ ! -x "$APP/venv/bin/python" ]]; then
  sudo -u "$USER" python3 -m venv "$APP/venv"
fi
sudo -u "$USER" "$APP/venv/bin/pip" install --upgrade pip
sudo -u "$USER" "$APP/venv/bin/pip" install -r "$APP/requirements.txt"

if [[ ! -f "$ENV_FILE" ]]; then
  TOKEN="$(openssl rand -hex 32 2>/dev/null || python3 -c 'import secrets; print(secrets.token_hex(32))')"
  cat > "$ENV_FILE" <<ENV
PET_ASTRO_ADMIN_TOKEN=$TOKEN
PET_ASTRO_DB_PATH=$APP/data/readings.db
PYTHONUNBUFFERED=1
PYTHONDONTWRITEBYTECODE=1
ENV
  chmod 600 "$ENV_FILE"
  echo "Создан $ENV_FILE. Токен админа сохранён там; не публикуйте его."
fi

install -m 644 "$SRC/deploy/lapki-astro.service" /etc/systemd/system/lapki-astro.service
systemctl daemon-reload
systemctl enable --now lapki-astro
systemctl restart lapki-astro
sleep 2
curl -fsS http://127.0.0.1:8000/api/health
echo
echo "Приложение установлено. Дальше: DNS, nginx/TLS, smoke-тесты — см. DEPLOY.md."
