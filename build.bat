@echo off
REM ===============================================================
REM  OIV Assembly.xml Generator — one-click PyInstaller build
REM  Usage:  Double-click or run `build.bat` in cmd/PowerShell
REM  Output: dist\OIV-Assembly-Generator.exe + dist\lang\
REM          and dist\OIV-Assembly-Generator-vX.Y.Z.zip
REM ===============================================================
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"

set APP_NAME=OIV-Assembly-Generator
set SCRIPT=oiv_gen_v8.py
set VERSION=1.0.0
set ZIP_NAME=%APP_NAME%-v%VERSION%.zip

echo [1/5] Checking Python ...
where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: python not found in PATH. Install Python 3.9+ from https://www.python.org/ and retry.
    exit /b 1
)
python --version

echo.
echo [2/5] Checking PyInstaller ...
pyinstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller not found. Installing via pip install pyinstaller ...
    python -m pip install pyinstaller || (echo Failed to install PyInstaller. & exit /b 2)
)
pyinstaller --version

echo.
echo [3/5] Cleaning old build/dist ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist "%APP_NAME%.spec" del /f /q "%APP_NAME%.spec"
if exist "%ZIP_NAME%" del /f /q "%ZIP_NAME%"

echo.
echo [4/5] Running PyInstaller --onefile --noconsole ...
REM `--add-data "lang;lang"` is Windows-only syntax (source;target)
REM On macOS/Linux replace the semicolon with a colon:  --add-data "lang:lang"
pyinstaller --noconfirm --clean --onefile --noconsole ^
    --name "%APP_NAME%" ^
    --add-data "lang;lang" ^
    "%SCRIPT%"
if errorlevel 1 (
    echo ERROR: PyInstaller failed. Check logs above.
    exit /b 3
)

echo.
echo [5/5] Creating release zip: dist\%ZIP_NAME%
REM If PowerShell is available, use Compress-Archive (standard on all modern Windows).
REM Fallback: use `tar.exe` (built into Windows 10 1803+).
pushd dist
if exist "%ZIP_NAME%" del /f /q "%ZIP_NAME%"
powershell -NoProfile -Command "Compress-Archive -Path '%APP_NAME%.exe','lang' -DestinationPath '%ZIP_NAME%' -Force" 2>nul
if errorlevel 1 (
    echo PowerShell Compress-Archive unavailable, falling back to tar.exe ...
    tar.exe -a -cf "%ZIP_NAME%" "%APP_NAME%.exe" "lang" || (
        echo ERROR: Failed to create zip. & popd & exit /b 4
    )
)
popd

echo.
echo ================================================================
echo  BUILD SUCCESS
echo   - EXE:  dist\%APP_NAME%.exe
echo   - Lang: dist\lang\
echo   - Zip:  dist\%ZIP_NAME%   ^(upload this zip to GitHub Releases^)
echo ================================================================
endlocal
