@echo off
chcp 65001 >nul
title SRMS-MATE Update

echo.
echo  ==========================================
echo             SRMS-MATE UPDATE
echo  ==========================================
echo.

docker info >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Docker Desktop is not running.
    pause
    exit /b 1
)

echo  Downloading the new version...
docker compose -f docker-compose.prod.yml pull

echo.
echo  Restarting the application...
docker compose -f docker-compose.prod.yml down
docker compose -f docker-compose.prod.yml up -d

echo.
echo  ==========================================
echo            UPDATE COMPLETE!
echo  ==========================================
echo.
timeout /t 3 /nobreak >nul
start http://localhost
pause
