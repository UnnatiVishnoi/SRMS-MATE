#!/bin/bash
# ============================================================
# INSTRUCTOR SCRIPT — Run ONCE on a machine with Internet
# access to prepare the Docker images.
#
# Result: images/ folder containing 4 .tar files
# To be copied to a USB drive or network share.
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
IMAGES_DIR="$ROOT_DIR/images"

cd "$ROOT_DIR"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║     SRMS-MATE OFFLINE IMAGES (PREP)      ║"
echo "╚══════════════════════════════════════════╝"
echo ""

mkdir -p "$IMAGES_DIR"

# ── Create a minimal .env.prod for the build ─────────────────
if [ ! -f .env.prod ]; then
    echo "Creating a temporary .env.prod file..."
    cat > .env.prod << 'EOF'
MYSQL_ROOT_PASSWORD=rootpass123
MYSQL_DATABASE=gimao
MYSQL_USER=gimao_user
MYSQL_PASSWORD=gimao_pass123
SECRET_KEY=django-insecure-tp-gimao-2026-xK8mP3qL9nR7vW2jH5tY1uA4sD6fG0cE
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_PASSWORD=Admin1234!
DJANGO_SUPERUSER_EMAIL=admin@gimao.fr
EOF
fi

# ── Build backend and nginx images ───────────────────────────
echo "[1/4] Building the backend image..."
docker compose -f docker-compose.prod.yml build backend

echo "[2/4] Building the nginx image..."
docker compose -f docker-compose.prod.yml build nginx

# ── Pull external images ─────────────────────────────────────
echo "[3/4] Downloading mariadb:10.6..."
docker pull mariadb:10.6

echo "[4/4] Downloading phpmyadmin..."
docker pull phpmyadmin/phpmyadmin

# ── Export images to .tar files ──────────────────────────────
echo ""
echo "Exporting images..."

docker save gimao/backend:latest   -o "$IMAGES_DIR/backend.tar"
echo "  ✔ backend.tar"

docker save gimao/nginx:latest     -o "$IMAGES_DIR/nginx.tar"
echo "  ✔ nginx.tar"

docker save mariadb:10.6           -o "$IMAGES_DIR/mariadb.tar"
echo "  ✔ mariadb.tar"

docker save phpmyadmin/phpmyadmin  -o "$IMAGES_DIR/phpmyadmin.tar"
echo "  ✔ phpmyadmin.tar"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║                DONE                      ║"
echo "║  Copy the images/ folder to student      ║"
echo "║  machines (USB drive, network, ...)      ║"
echo "╚══════════════════════════════════════════╝"
echo ""
