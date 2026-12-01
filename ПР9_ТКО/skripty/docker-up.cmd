@echo off
cd /d "%~dp0.."
docker compose up -d --build
docker compose ps
