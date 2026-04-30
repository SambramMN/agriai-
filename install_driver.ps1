# AgriAI - CP2102 Driver Auto-Installer (Self-Elevating)
# Just double-click this file or run: powershell -ExecutionPolicy Bypass -File install_driver.ps1

# Self-elevate to admin
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "Requesting administrator privileges..."
    Start-Process powershell.exe "-ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

Write-Host "============================================"
Write-Host "  AgriAI - CP2102 USB Driver Installer"
Write-Host "============================================"
Write-Host ""

# Step 1: Download
Write-Host "[1/3] Downloading CP2102 driver..."
$zipPath = "$env:TEMP\cp210x_driver.zip"
$extractPath = "$env:TEMP\cp210x_driver"
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri "https://www.silabs.com/documents/public/software/CP210x_Universal_Windows_Driver.zip" -OutFile $zipPath -UseBasicParsing
    Write-Host "   Downloaded OK"
} catch {
    Write-Host "   Download failed: $_"
    Write-Host "   Manual download: https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers"
    Read-Host "Press Enter to exit"
    exit 1
}

# Step 2: Extract
Write-Host "[2/3] Extracting..."
if (Test-Path $extractPath) { Remove-Item $extractPath -Recurse -Force }
Expand-Archive -Path $zipPath -DestinationPath $extractPath -Force
Write-Host "   Extracted OK"

# Step 3: Install
Write-Host "[3/3] Installing driver..."
$infFiles = Get-ChildItem -Path $extractPath -Recurse -Filter "*.inf"
foreach ($inf in $infFiles) {
    Write-Host "   Installing: $($inf.Name)"
    pnputil /add-driver $inf.FullName /install 2>&1 | ForEach-Object { Write-Host "   $_" }
}

# Rescan
Write-Host ""
Write-Host "Rescanning devices..."
pnputil /scan-devices 2>&1 | ForEach-Object { Write-Host "   $_" }

# Verify
Start-Sleep -Seconds 3
$device = Get-PnpDevice | Where-Object { $_.InstanceId -match 'VID_10C4' } | Select-Object -First 1
if ($device -and $device.Status -eq 'OK') {
    Write-Host ""
    Write-Host "SUCCESS! CP2102 driver installed. Device: $($device.FriendlyName)"
    Write-Host ""
    Write-Host "Now run:  py app.py"
    Write-Host "Open:     http://localhost:5000"
} else {
    Write-Host ""
    Write-Host "Driver installed but device may need replug. Unplug and replug ESP32 USB cable."
}

Write-Host ""
Read-Host "Press Enter to close"
