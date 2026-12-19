# ============================================================================
#  Construcción completa de MercaFácil (pasos 4, 5, 6 y 8 del proceso)
#  Uso:  powershell -ExecutionPolicy Bypass -File construir.ps1
# ============================================================================
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = ".\.venv\Scripts\python.exe"

function Paso($texto) { Write-Host "`n=== $texto ===" -ForegroundColor Green }

# Con MERCAFACIL_CAPTURAS=1 se toma un pantallazo de esta consola en cada etapa (para el video).
function Capturar($nombre) {
    if ($env:MERCAFACIL_CAPTURAS -eq "1") { & $py herramientas\capturar_consola.py $nombre }
}

Write-Host "Construcción de MercaFácil - $(Get-Date -Format 'dd/MM/yyyy HH:mm')" -ForegroundColor Cyan
& $py --version

Paso "1/5 Pruebas automáticas (unittest)"
& $py -m unittest discover -s tests
if ($LASTEXITCODE -ne 0) { throw "Las pruebas fallaron: no se construye el ejecutable." }
Capturar "a_pruebas"

Paso "2/5 Lark genera el analizador del lenguaje (compilador de compiladores)"
& $py herramientas\generar_parser.py
if ($LASTEXITCODE -ne 0) { throw "No se pudo generar el analizador." }
Capturar "b_lark"

Paso "3/5 PyInstaller: compilación a bytecode y enlace -> dist\MercaFacil\MercaFacil.exe"
& $py -m PyInstaller --noconfirm --clean --distpath dist --workpath build empaquetado\MercaFacil.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló." }
Capturar "c_pyinstaller"

Paso "4/5 Versión portable de un solo archivo -> dist\MercaFacil_portable.exe"
$env:MERCAFACIL_UN_ARCHIVO = "1"
& $py -m PyInstaller --noconfirm --distpath dist --workpath build\portable empaquetado\MercaFacil.spec
Remove-Item Env:\MERCAFACIL_UN_ARCHIVO
if ($LASTEXITCODE -ne 0) { throw "PyInstaller (portable) falló." }

Paso "5/5 Instalador con Inno Setup -> dist\Instalador_MercaFacil_1.1.0.exe"
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
          "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
          "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc /Q empaquetado\instalador.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló." }
} else {
    Write-Host "Inno Setup no está instalado: se omite el instalador (winget install JRSoftware.InnoSetup)." -ForegroundColor Yellow
}

Paso "Listo"
Get-ChildItem dist -File | Select-Object Name, @{n="MB"; e={[math]::Round($_.Length / 1MB, 1)}}, LastWriteTime |
    Format-Table -AutoSize | Out-Host
$carpeta = (Get-ChildItem dist\MercaFacil -Recurse -File | Measure-Object Length -Sum)
Write-Host ("dist\MercaFacil: {0} archivos, {1} MB (programa + bibliotecas enlazadas)" -f $carpeta.Count, [math]::Round($carpeta.Sum / 1MB, 1))
Capturar "d_resultado"
