Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

function Write-Reply($Reply) {
    [Console]::WriteLine(($Reply | ConvertTo-Json -Compress -Depth 4))
}

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Globalization.Language, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
    $null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Foundation, ContentType=WindowsRuntime]

    $script:asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1

    $defaultEngine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    $engines = @{}
    foreach ($language in [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages) {
        $key = $language.LanguageTag.Split('-')[0]
        if ($key -in 'pt', 'en' -and !$engines.ContainsKey($key)) {
            $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language)
            if ($null -ne $engine) { $engines[$key] = $engine }
        }
    }
    if ($null -eq $defaultEngine -and $engines.Count -eq 0) { throw 'No OCR language' }
    Write-Reply @{ ready = $true }
} catch {
    Write-Reply @{ ready = $false }
    exit 1
}

function Await-Result($Operation, [Type]$ResultType) {
    $task = $script:asTask.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    return $task.GetAwaiter().GetResult()
}

function Read-Region($Engine, [string]$Png) {
    $stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
    $writable = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($stream)
    try {
        $bytes = [Convert]::FromBase64String($Png)
        $writable.Write($bytes, 0, $bytes.Length)
        $writable.Flush()
        $stream.Seek(0)
        $decoder = Await-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        if ($decoder.PixelWidth -gt 1200 -or $decoder.PixelHeight -gt 340) { return $null }
        $bitmap = Await-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $result = Await-Result ($Engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            return $result.Text
        } finally {
            $bitmap.Dispose()
        }
    } finally {
        $writable.Dispose()
        $stream.Dispose()
    }
}

while ($null -ne ($line = [Console]::ReadLine())) {
    try {
        $request = ConvertFrom-Json -InputObject $line
        $engine = $engines[$request.language]
        if ($null -eq $engine) { $engine = $defaultEngine }
        if ($null -eq $engine) { Write-Reply @{ unavailable = $true }; continue }
        $regions = @{}
        $success = $false
        foreach ($region in $request.regions.PSObject.Properties) {
            try {
                $regions[$region.Name] = Read-Region $engine $region.Value
                $success = $true
            } catch {
                $regions[$region.Name] = $null
            }
        }
        if ($success) { Write-Reply @{ regions = $regions } }
        else { Write-Reply @{ unavailable = $true } }
    } catch {
        Write-Reply @{ unavailable = $true }
    }
}
