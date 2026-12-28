@echo off
chcp 65001 >nul
title SRMS-MATE Reinstallation

echo  This script will remove the previous installation and reinstall SRMS-MATE cleanly.
echo  WARNING: existing data will be erased.
echo.
pause

:: Docker check
docker info >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Docker Desktop is not running.
    echo  Launch Docker Desktop, wait until the whale icon is stable,
    echo  then double-click this file again.
    pause
    exit /b 1
)

echo  [1/5] Stopping and removing the previous installation...
docker compose -f docker-compose.prod.yml down -v >nul 2>&1
docker rmi aminata11/gimao-backend:latest aminata11/gimao-nginx:latest >nul 2>&1

echo  [2/5] Creating the configuration file...
(
echo MYSQL_ROOT_PASSWORD=rootpass123
echo MYSQL_DATABASE=gimao
echo MYSQL_USER=gimao_user
echo MYSQL_PASSWORD=gimao_pass123
echo SECRET_KEY=django-insecure-tp-gimao-2026-xK8mP3qL9nR7vW2jH5tY1uA4sD6fG0cE
echo DJANGO_SUPERUSER_USERNAME=admin
echo DJANGO_SUPERUSER_PASSWORD=Admin1234!
echo DJANGO_SUPERUSER_EMAIL=admin@gimao.fr
) > .env.prod
copy .env.prod .env >nul

echo  [3/5] Downloading the latest images...
docker compose -f docker-compose.prod.yml pull
if errorlevel 1 goto erreur

echo  [4/5] Starting the application...
docker compose -f docker-compose.prod.yml up -d
if errorlevel 1 goto erreur

echo  [5/5] Initializing the database (please wait)...
timeout /t 15 /nobreak >nul
docker compose -f docker-compose.prod.yml exec backend python manage.py migrate
docker compose -f docker-compose.prod.yml exec backend python manage.py init_data
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_tp_data
if errorlevel 1 goto erreur

timeout /t 3 /nobreak >nul
start http://localhost
goto fin

:erreur
echo.
echo  An error occurred. Contact the SRMS-MATE support team.
pause
exit /b 1

:fin
echo  The application is ready at http://localhost
pause
