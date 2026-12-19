# Installs the agency toolkit on Windows (see docs/TOOLKIT.md). Same result as setup-toolkit.sh.
# Usage (PowerShell, inside the repo):  powershell -ExecutionPolicy Bypass -File scripts\setup-toolkit.ps1 [-NoSystem]
param([switch]$NoSystem)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not $NoSystem) {
  if (Get-Command winget -ErrorAction SilentlyContinue) {
    # FFmpeg (video), Tesseract (OCR), Pandoc, ImageMagick.
    # Skip a tool that already works from PATH (e.g. an FFmpeg installed another way), else install it once.
    $tools = [ordered]@{ "ffmpeg" = "Gyan.FFmpeg"; "tesseract" = "UB-Mannheim.TesseractOCR"; "pandoc" = "JohnMacFarlane.Pandoc"; "magick" = "ImageMagick.ImageMagick" }
    foreach ($cmd in $tools.Keys) {
      if (Get-Command $cmd -ErrorAction SilentlyContinue) { continue }
      $id = $tools[$cmd]
      winget list --id $id -e | Out-Null
      if ($LASTEXITCODE -ne 0) { winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements }
    }
    # Tesseract: put it on the user PATH and add Arabic (the winget build ships English only).
    $tess = "C:\Program Files\Tesseract-OCR"
    if (Test-Path "$tess\tesseract.exe") {
      $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
      if ($userPath -notlike "*$tess*") { [Environment]::SetEnvironmentVariable("Path", "$userPath;$tess", "User") }
      $env:Path += ";$tess"
      $ara = "$tess\tessdata\ara.traineddata"
      if (-not (Test-Path $ara)) {
        try {
          Invoke-WebRequest "https://github.com/tesseract-ocr/tessdata_fast/raw/main/ara.traineddata" -OutFile "$env:TEMP\ara.traineddata"
          Start-Process powershell -Verb RunAs -Wait -ArgumentList "-NoProfile -Command Copy-Item '$env:TEMP\ara.traineddata' '$ara'"
        } catch { Write-Warning "Could not add Arabic OCR: copy ara.traineddata into $tess\tessdata yourself." }
      }
    }
    Write-Host "Open a new terminal afterwards so ffmpeg is on PATH."
  } else {
    Write-Warning "winget not found: install FFmpeg yourself (https://www.gyan.dev/ffmpeg/builds/)."
  }
}

$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
if ($py -eq "py") { & py -3 -m venv .venv-toolkit } else { & python -m venv .venv-toolkit }
$vpy = ".venv-toolkit\Scripts\python.exe"
& $vpy -m pip install -q --upgrade pip
& $vpy -m pip install -q -r tools\requirements.txt
& $vpy -m pip install -q -r tools\requirements-media.txt
& $vpy -m playwright install chromium

& $vpy tools\scrape\fetch.py --selftest
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) { & $vpy tools\media\reel.py --selftest }
else { Write-Warning "ffmpeg not on PATH yet: open a new terminal and run  $vpy tools\media\reel.py --selftest" }
Write-Host "Toolkit ready. Python: $vpy"
