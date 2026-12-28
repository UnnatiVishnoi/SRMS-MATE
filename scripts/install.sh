#!/bin/bash
# ============================================================
# STUDENT SCRIPT — Install SRMS-MATE without a Docker account
#
# Prerequisites:
#   - Docker Desktop running
#   - Git installed
#   - The images/ folder present in the project root
#     (provided by the instructor on USB drive or network)
#
# Usage (Git Bash):
#   bash scripts/install.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
IMAGES_DIR="$ROOT_DIR/images"

cd "$ROOT_DIR"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║         SRMS-MATE INSTALLATION           ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Docker check ──────────────────────────────────────────────
if ! docker info > /dev/null 2>&1; then
    echo "ERROR: Docker Desktop is not running."
    echo "Launch Docker Desktop, wait until the whale icon is stable,"
    echo "then run this script again."
    exit 1
fi

# ── Check the images/ folder ──────────────────────────────────
REQUIRED_IMAGES=("backend.tar" "nginx.tar" "mariadb.tar" "phpmyadmin.tar")
for img in "${REQUIRED_IMAGES[@]}"; do
    if [ ! -f "$IMAGES_DIR/$img" ]; then
        echo "ERROR: file images/$img not found."
        echo "Make sure you copied the images/ folder provided by the instructor."
        exit 1
    fi
done

# ── Load images ───────────────────────────────────────────────
echo "[1/5] Loading Docker images..."
for img in "${REQUIRED_IMAGES[@]}"; do
    echo "  Loading $img..."
    docker load -i "$IMAGES_DIR/$img"
done
echo "  ✔ Images loaded"

# ── Create the .env.prod file ─────────────────────────────────
echo ""
echo "[2/5] Creating the configuration file..."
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
cp .env.prod .env
echo "  ✔ .env.prod created"

# ── Start containers ──────────────────────────────────────────
echo ""
echo "[3/5] Starting the application..."
docker compose -f docker-compose.prod.yml up -d
echo "  ✔ Containers started"

# ── Migrations ────────────────────────────────────────────────
echo ""
echo "[4/5] Initializing the database..."
docker compose -f docker-compose.prod.yml exec backend python manage.py migrate tasks --fake
docker compose -f docker-compose.prod.yml exec backend python manage.py migrate
docker compose -f docker-compose.prod.yml exec backend python manage.py init_data
echo "  ✔ Database initialized"

# ── Seed ──────────────────────────────────────────────────────
echo ""
echo "[5/5] Loading demonstration data..."
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_tp_data
echo "  ✔ Data loaded"

# ── Summary ───────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║         INSTALLATION COMPLETE!           ║"
echo "║                                          ║"
echo "║  Open your browser at:                   ║"
echo "║  http://localhost                        ║"
echo "╚══════════════════════════════════════════╝"
echo ""
