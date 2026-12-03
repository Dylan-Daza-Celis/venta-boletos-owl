$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskRuntime = Join-Path $taskRoot '.runtime'
New-Item -ItemType Directory -Force -Path $taskRuntime | Out-Null
# Versión fijada para reproducir las comprobaciones; no cambia la configuración del sistema.
$taskAssets = Invoke-RestMethod 'https://api.adoptium.net/v3/assets/version/17.0.17%2B10?architecture=x64&image_type=jdk&os=windows&vendor=eclipse'
$taskPackage = $taskAssets[0].binaries[0].package
$taskArchive = Join-Path $taskRuntime 'java.zip'
Invoke-WebRequest -Uri $taskPackage.link -OutFile $taskArchive
if ((Get-FileHash -LiteralPath $taskArchive -Algorithm SHA256).Hash.ToLower() -ne $taskPackage.checksum) { throw 'SHA-256 de Java incorrecto.' }
$taskPackage | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $taskRuntime 'java-package.json')
Expand-Archive -LiteralPath $taskArchive -DestinationPath (Join-Path $taskRuntime 'java') -Force
Get-ChildItem -LiteralPath (Join-Path $taskRuntime 'java') -Recurse -Filter java.exe | ForEach-Object { & $_.FullName -version }
