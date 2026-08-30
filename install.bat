@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   Nova setup - this installs everything, one time only
echo   (a few minutes, mostly downloading the AI model)
echo ============================================================
echo.

:: --- 1. Python ---
where python >nul 2>nul
if errorlevel 1 (
    echo [X] Python not found.
    echo     Install Python 3.11+ from https://python.org ^(check "Add to PATH"^)
    echo     then run this script again.
    pause
    exit /b 1
)
echo [OK] Python found.

:: --- 2. Ollama ---
set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
where ollama >nul 2>nul
if not errorlevel 1 set "OLLAMA_EXE=ollama"

if not exist "%OLLAMA_EXE%" if not "%OLLAMA_EXE%"=="ollama" (
    echo [..] Ollama not found - installing it now...
    where winget >nul 2>nul
    if not errorlevel 1 (
        winget install --id Ollama.Ollama --silent --accept-package-agreements --accept-source-agreements
    ) else (
        echo     Downloading the Ollama installer...
        powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile '%TEMP%\OllamaSetup.exe'"
        echo     Running installer...
        "%TEMP%\OllamaSetup.exe" /SILENT /NORESTART
    )
    if exist "%OLLAMA_EXE%" (
        echo [OK] Ollama installed.
    ) else (
        echo [X] Ollama install may have failed. Install manually from https://ollama.com then re-run this script.
        pause
        exit /b 1
    )
) else (
    echo [OK] Ollama already installed.
)

:: --- 3. Pull the model ---
echo [..] Pulling qwen3:8b ^(~5GB, one-time download^)...
"%OLLAMA_EXE%" pull qwen3:8b
if errorlevel 1 (
    echo [X] Model pull failed. Make sure the Ollama app is running, then re-run this script.
    pause
    exit /b 1
)
echo [OK] Model ready.

:: --- 4. Python virtual environment ---
if not exist ".venv" (
    echo [..] Creating Python virtual environment...
    python -m venv .venv
)
echo [OK] Virtual environment ready.

:: --- 5. Dependencies ---
echo [..] Installing dependencies ^(quiet, may take a minute^)...
".venv\Scripts\python.exe" -m pip install --upgrade pip -q
".venv\Scripts\pip.exe" install -r requirements.txt -q
if errorlevel 1 (
    echo [X] Dependency install failed - see errors above.
    pause
    exit /b 1
)
echo [OK] Dependencies installed.

:: --- 6. App icon ---
".venv\Scripts\python.exe" -m assistant.gui.icon

:: --- 7. Shortcuts (Desktop + auto-start on login) ---
echo [..] Creating shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -File "setup_shortcuts.ps1"

echo.
echo ============================================================
echo   Setup complete. Launching Nova now...
echo   A "Nova" shortcut is on your Desktop, and it will also
echo   auto-start next time you log into Windows.
echo ============================================================
start "" ".venv\Scripts\pythonw.exe" "main.py"

echo.
echo You can close this window now.
pause >nul 2>nul
