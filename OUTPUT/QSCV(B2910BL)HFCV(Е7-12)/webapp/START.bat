@echo off
rem ============================================================
rem  QSCV(B2910BL)HFCV(E7-12) - rabochee mesto izmerenij C-V
rem
rem  Launcher for Windows. On first start it installs everything
rem  by itself: Node.js (portable, no admin rights), npm packages,
rem  database (Prisma/SQLite), then builds the application,
rem  starts the local server and opens the browser.
rem
rem  Usage (GNU-style flags are accepted too):
rem    START.bat              - work mode (production)
rem    START.bat dev          - developer mode
rem    START.bat -Rebuild     - force full rebuild
rem    START.bat -Port 3001   - use a specific port
rem
rem  Examples:
rem    START.bat --dev --port 3005
rem    START.bat --rebuild
rem ============================================================
title QSCV(B2910BL)HFCV(E7-12)
setlocal

rem Normalize GNU-style arguments to PowerShell style
rem (--dev -> dev, --rebuild -> -Rebuild, --port -> -Port)
set "LAUNCHER_ARGS="
:parse_args
if "%~1"=="" goto run_launcher
set "A=%~1"
if "%A:~0,2%"=="--" set "A=-%A:~2%"
if /i "%A%"=="-dev" set "A=dev"
set "LAUNCHER_ARGS=%LAUNCHER_ARGS% %A%"
shift
goto parse_args

:run_launcher
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0launcher\launcher.ps1" %LAUNCHER_ARGS%
if errorlevel 1 pause
