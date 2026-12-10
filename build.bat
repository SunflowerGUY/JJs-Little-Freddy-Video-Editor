@echo off
setlocal enabledelayedexpansion

echo ============================================
echo  Little Freddy Video Editor - PyInstaller Build Script
echo ============================================
echo.

:: --- Step 1: Scan and enumerate Python files safely ---
echo Scanning for Little Freddy Video Editor scripts (newest first)...
echo ---------------------------------------------------
set count=0
for /f "delims=" %%f in ('dir /b /o-n "LITTLE FREDDY_v*-W.py"') do (
    set /a count+=1
    set "script[!count!]=%%f"
    echo [!count!] %%f
)

:: Safe single-line check: Prevents crashing on path parentheses
if "%count%"=="0" echo ERROR: No "LITTLE FREDDY_v*-W.py" script found.& pause& exit /b 1
echo.

set choice=1
if "%count%"=="1" goto chosen
:select
set /p choice="Enter the number of the script to compile (1-%count%): "

:: Validate user selection
if not defined script[%choice%] (
    echo [INVALID] Selection out of range. Please try again.
    echo.
    goto select
)

:chosen
:: Extract chosen script name and base filename safely
for /f "delims=" %%i in ("!script[%choice%]!") do (
    set "chosen_script=%%i"
    set "base_name=%%~ni"
)

echo.
echo Selected Script: !chosen_script!
echo Executable Target Name: !base_name!
echo ---------------------------------------------------
echo.

:: --- Stop any running process before building ---
echo Stopping any running !base_name!.exe process...

taskkill /f /im "!base_name!.exe" >nul 2>&1
if errorlevel 1 echo   No running !base_name!.exe process found.
if not errorlevel 1 echo   Stopped running !base_name!.exe process.
echo.

:: --- Install required packages ---
echo [1/4] Installing dependencies...
pip install pyinstaller customtkinter Pillow tkinterdnd2
if %ERRORLEVEL% neq 0 echo ERROR: pip install failed. Make sure Python is on PATH.& pause& exit /b 1
echo.

:: --- Clean old build artifacts ---
echo [2/4] Cleaning old build artifacts and regenerating icon...
if exist "build" rmdir /s /q "build" && echo   Removed: build\
:: If python script exists, execute it
if exist "generate_ico.py" python generate_ico.py
echo.

:: --- Run PyInstaller ---
echo [3/4] Running PyInstaller...
python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "!base_name!" ^
    --icon="FF-V-app_icon.ico" ^
    --add-data "FF-V-app_icon.ico;." ^
    --add-data "Ffffreddy.mp4;." ^
    --add-data "freddy-finish.mp3;." ^
    --add-data "ARTWORK\carbon_band.png;." ^
    --add-data "ARTWORK\black_levels_parade.png;." ^
    --add-data "ARTWORK\cup-of-coffee.png;." ^
    --add-data "ARTWORK\gamma_curves.png;." ^
    --add-data "ARTWORK\Drag & Drop (transparent, full size).png;." ^
    --add-data "ARTWORK\pointing-hand.png;." ^
    --add-data "ARTWORK\Pale Blue Buttons\*.png;Pale Blue Buttons" ^
    --collect-data customtkinter ^
    --collect-all tkinterdnd2 ^
    "!chosen_script!"

if %ERRORLEVEL% neq 0 goto build_failed
echo.

:: The same EXE under the name that never changes, for upgrades and the installer
:: (29 Nov 2026). The version-numbered one stays, for our own use.
copy /y "dist\!base_name!.exe" "dist\JJ-Little-Freddy.exe" >nul
if errorlevel 1 goto copy_failed

:: --- Done ---
echo [4/4] Build complete!
echo.
echo  Output: dist\!base_name!.exe  (ffmpeg.exe and ffprobe.exe are copied there too)
echo          dist\JJ-Little-Freddy.exe  (the same EXE: the one to send out)
echo.
echo  To distribute:
echo    1. Copy dist\JJ-Little-Freddy.exe to your target folder.
echo    2. Place ffmpeg.exe, ffprobe.exe and "Little Freddy Help.html" in the SAME folder as it.
echo    3. Double-click JJ-Little-Freddy.exe to run.
echo.
:: --- Which of the app's packages have updates: only shown, nothing installed (31 Oct 2026) ---
if exist "check_updates.py" python check_updates.py pyinstaller customtkinter Pillow tkinterdnd2
echo ============================================
if exist "ffmpeg.exe" copy ffmpeg.exe .\dist >nul
if exist "ffprobe.exe" copy ffprobe.exe .\dist >nul
:: The help file beside the EXE (5 Nov 2026): remade from HELP\help_source.html, so it has this version.
if exist "HELP\make_help.py" python "HELP\make_help.py"
if exist "Little Freddy Help.html" copy /y "Little Freddy Help.html" .\dist >nul && echo  Help: Little Freddy Help.html
goto end

:copy_failed
echo.
echo ERROR: dist\!base_name!.exe was built, but dist\JJ-Little-Freddy.exe couldn't be
echo  replaced: close it if it's running, then build again.
pause
exit /b 1

:build_failed
echo.
echo ERROR: PyInstaller build failed. See output above.
pause
exit /b 1

:end
pause
