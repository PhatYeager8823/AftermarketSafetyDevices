@echo off
title Aftermarket Safety AI - Master Starter
color 0A

echo ===================================================
echo      KHOI DONG HE THONG GIAM SAT TAI XE (FLEET AI)
echo ===================================================
echo.

echo [1/3] Kiem tra va khoi dong Docker (PostgreSQL ^& pgAdmin)...
:: Tu dong mo Docker Desktop
start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
echo Vui long doi 15 giay de Docker load...
timeout /t 15 /nobreak > NUL
echo Kich hoat cac Container Database...
docker-compose up -d

echo.
echo [2/3] Kich hoat Backend AI (FastAPI ^& YOLO)...
:: Chay file ps1 cua ban trong mot cua so rieng
start "AI Backend" powershell.exe -ExecutionPolicy Bypass -File ".\run_app.ps1"

echo Dang cho Server 8005 san sang (25 giay)...
timeout /t 25 /nobreak > NUL

echo.
echo [3/3] Mo Giao dien quan ly (Dashboard)...
echo Mo Giao dien Tai xe (Driver View)...
start chrome "http://localhost:8005/"
timeout /t 1 /nobreak > NUL

echo Mo Giao dien Trung tam dieu hanh (Admin)...
start chrome "http://localhost:8005/admin"
timeout /t 1 /nobreak > NUL

echo Mo Quan tri Database (pgAdmin)...
start chrome "http://localhost:5055"
timeout /t 1 /nobreak > NUL

echo Mo trang Cloudinary (Luu tru anh)...
start chrome "https://cloudinary.com/console"
timeout /t 1 /nobreak > NUL

echo Mo trang Qdrant Vector Console (Vector DB)...
start chrome "http://localhost:6333/dashboard"

echo.
echo ===================================================
echo HOAN TAT! HE THONG DA SAN SANG DE GIAM SAT.
echo Chuc ban bao ve do an tot nghiep thanh cong ruc ro!
echo ===================================================
pause
