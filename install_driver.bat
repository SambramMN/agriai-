@echo off
echo ============================================================
echo   AgriAI - CP2102 USB Driver Installer
echo   (Run this as Administrator - Right click, Run as Admin)
echo ============================================================
echo.

:: Check admin
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Please right-click this file and select "Run as Administrator"
    pause
    exit /b 1
)

echo [1/4] Downloading CP2102 driver from Silicon Labs...
powershell -Command "Invoke-WebRequest -Uri 'https://www.silabs.com/documents/public/software/CP210x_Universal_Windows_Driver.zip' -OutFile '%TEMP%\cp210x_driver.zip' -UseBasicParsing"
if %errorlevel% neq 0 (
    echo ERROR: Download failed. Please check internet connection.
    echo Manual download: https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers
    pause
    exit /b 1
)

echo [2/4] Extracting driver files...
powershell -Command "Expand-Archive -Path '%TEMP%\cp210x_driver.zip' -DestinationPath '%TEMP%\cp210x_driver' -Force"

echo [3/4] Installing driver...
pnputil /add-driver "%TEMP%\cp210x_driver\CP210x_Universal_Windows_Driver\silabser.inf" /install
if %errorlevel% neq 0 (
    :: Try alternate path
    for /r "%TEMP%\cp210x_driver" %%f in (*.inf) do (
        echo   Trying %%f ...
        pnputil /add-driver "%%f" /install
    )
)

echo [4/4] Rescanning devices...
pnputil /scan-devices

echo.
echo ============================================================
echo   DONE! CP2102 driver installed.
echo   Now close this window and run: py app.py
echo ============================================================
pause
