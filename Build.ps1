param(
    [string]$Python = 'python',
    [string]$Wix = 'wix',
    [string]$Dotnet = 'dotnet',
    [string]$Destination = (Join-Path $PSScriptRoot 'dist'),
    [string]$WorkDirectory = (Join-Path $PSScriptRoot 'build')
)

$ErrorActionPreference = 'Stop'
if (-not (Get-Command cl.exe -ErrorAction SilentlyContinue)) {
    throw 'Abra o Developer PowerShell do Visual Studio para x64 antes de executar o build.'
}
$outputPath = (New-Item -Path $Destination -ItemType Directory -Force).FullName
$temporaryPath = (New-Item -Path $WorkDirectory -ItemType Directory -Force).FullName
$previousCache = $env:PYINSTALLER_CONFIG_DIR
$env:PYINSTALLER_CONFIG_DIR = Join-Path $temporaryPath 'cache'
Push-Location -LiteralPath $PSScriptRoot
try {
    $updateActions = Join-Path $temporaryPath 'InstallerUpdate.dll'
    $compilerArguments = @(
        '/nologo', '/LD', '/MT', '/O2', '/W4', '/WX', '/utf-8',
        "/Fo$(Join-Path $temporaryPath 'InstallerUpdate.obj')", "/Fe$updateActions",
        (Join-Path $PSScriptRoot 'InstallerUpdate.c'), 'msi.lib',
        '/link', '/MACHINE:X64', '/INCREMENTAL:NO', "/IMPLIB:$(Join-Path $temporaryPath 'InstallerUpdate.lib')"
    )
    & cl.exe @compilerArguments
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao compilar a ação de atualização do instalador.' }

    $indexData = '{0}:.' -f (Join-Path $PSScriptRoot 'index.html')
    $staticData = '{0}:static' -f (Join-Path $PSScriptRoot 'static')
    $ocrData = '{0}:.' -f (Join-Path $PSScriptRoot 'tracker_ocr.ps1')
    $bundleArguments = @(
        '--noconfirm', '--onefile', '--name', 'MillenniumServer',
        '--icon', (Join-Path $PSScriptRoot 'millennium.ico'),
        '--version-file', (Join-Path $PSScriptRoot 'WindowsVersion.txt'),
        '--add-data', $indexData, '--add-data', $staticData, '--add-data', $ocrData, '--collect-submodules', 'uvicorn',
        '--exclude-module', 'numpy',
        '--distpath', $temporaryPath, '--workpath', (Join-Path $temporaryPath 'pyinstaller'),
        '--specpath', $temporaryPath, 'backend.py'
    )
    & $Python -m PyInstaller @bundleArguments
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar MillenniumServer.exe.' }

    $desktopPath = Join-Path $temporaryPath 'desktop'
    $desktopIntermediate = (Join-Path $temporaryPath 'desktop-obj') + '/'
    & $Dotnet build desktop/MillenniumCompanion.csproj --nologo -c Release -o $desktopPath "-p:BaseIntermediateOutputPath=$desktopIntermediate" -p:Version=0.7.40
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao compilar a janela do Millennium Companion.' }

    $server = Join-Path $temporaryPath 'MillenniumServer.exe'
    $loader = Join-Path $desktopPath 'WebView2Loader.dll'
    if (-not (Test-Path -LiteralPath $loader -PathType Leaf)) {
        $loader = Join-Path $desktopPath 'runtimes/win-x64/native/WebView2Loader.dll'
    }
    $installer = Join-Path $outputPath 'MillenniumCompanion-0.7.40-x64.msi'
    & $Wix build Millennium.wxs -arch x64 -culture pt-BR -ext WixToolset.UI.wixext -ext WixToolset.Util.wixext -d "DesktopPath=$desktopPath" -d "WebViewLoader=$loader" -d "ServerExe=$server" -d "UpdateActionsDll=$updateActions" -pdbtype none -out $installer
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar o instalador MSI.' }

    $desktopProject = [xml](Get-Content -LiteralPath 'desktop/MillenniumCompanion.csproj' -Raw)
    $tag = $desktopProject.Project.PropertyGroup.InformationalVersion
    $msiFile = Get-Item -LiteralPath $installer
    $msiHash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
    $repository = 'https://github.com/samvieiracar-debug/Millenion-Companion'
    @{
        draft = $false
        prerelease = $false
        tag_name = $tag
        assets = @(@{
            name = $msiFile.Name
            size = $msiFile.Length
            digest = "sha256:$msiHash"
            browser_download_url = "$repository/releases/download/$tag/$($msiFile.Name)"
        })
    } | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $outputPath 'millennium-update.json') -Encoding UTF8
}
finally {
    Pop-Location
    $env:PYINSTALLER_CONFIG_DIR = $previousCache
}
