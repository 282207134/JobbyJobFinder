param(
    [string]$Device = '127.0.0.1:5555',
    [string]$ApkPath
)

$ErrorActionPreference = 'Stop'
$Project = Split-Path -Parent $PSScriptRoot
$Adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
$Package = 'com.jobby.jobby_job_finder'
$Remote = "/sdcard/Android/data/$Package/files/jobby-captures"
$Output = Join-Path $Project 'docs\screenshots'
if (-not (Test-Path -LiteralPath $Adb)) { $Adb = (Get-Command adb).Source }

function Invoke-Adb {
    & $Adb -s $Device @args
    if ($LASTEXITCODE -ne 0) { throw "ADB exited with code $LASTEXITCODE" }
}

$OriginalSize = if ((Invoke-Adb shell wm size) -match 'Override size:\s*(\S+)') { ((Invoke-Adb shell wm size | Select-String 'Override size').Line -split ':\s*')[1] }
$OriginalDensity = if ((Invoke-Adb shell wm density) -match 'Override density:\s*(\S+)') { ((Invoke-Adb shell wm density | Select-String 'Override density').Line -split ':\s*')[1] }
$Abi = (Invoke-Adb shell getprop ro.product.cpu.abi).Trim()
$Target = switch ($Abi) {
    'x86_64' { 'android-x64' }
    'arm64-v8a' { 'android-arm64' }
    default { throw "Unsupported ABI $Abi" }
}
Push-Location $Project
try {
    $Apk = if ($ApkPath) {
        Get-Item -LiteralPath $ApkPath
    } else {
        flutter build apk --debug --target-platform $Target --target tool/capture.dart |
            Out-Host
        if ($LASTEXITCODE -ne 0) { throw 'Screenshot APK build failed' }
        @('build_temp\app\outputs\flutter-apk\app-debug.apk',
          'build\app\outputs\flutter-apk\app-debug.apk') |
            Where-Object { Test-Path -LiteralPath $_ } |
            Get-Item | Sort-Object LastWriteTime -Descending |
            Select-Object -First 1
    }
    if (-not $Apk) { throw 'Screenshot APK path not found' }
    Invoke-Adb shell wm size 750x1624
    Invoke-Adb shell wm density 320
    Invoke-Adb install -r $Apk.FullName
    Invoke-Adb shell am force-stop $Package
    $null = & $Adb -s $Device shell rm -f "$Remote/complete.json"
    Invoke-Adb shell am start -n "$Package/.MainActivity"
    $Ready = $false
    for ($Count = 0; $Count -lt 260; $Count++) {
        $null = & $Adb -s $Device shell test -f "$Remote/complete.json"
        if ($LASTEXITCODE -eq 0) { $Ready = $true; break }
        Start-Sleep -Seconds 2
    }
    if (-not $Ready) { 
        Invoke-Adb logcat -d -s flutter | Select-Object -Last 30
        throw 'Timed out waiting for the Flutter screenshots'
    }
    New-Item -ItemType Directory -Path $Output -Force | Out-Null
    @"
import io, json, pathlib, subprocess, tarfile
from PIL import Image
output=pathlib.Path(r'$Output')
data=subprocess.check_output([r'$Adb','-s','$Device','exec-out',
    'tar','-cf','-','-C',r'$Remote','.'])
with tarfile.open(fileobj=io.BytesIO(data)) as archive:
    index=next(member for member in archive if member.name.endswith('/complete.json'))
    expected={entry.replace(':','-') for entry in json.load(archive.extractfile(index))}
    produced=set()
    for member in archive.getmembers():
        key=pathlib.Path(member.name).stem
        if member.name.endswith('.png') and key in expected:
            with Image.open(archive.extractfile(member)) as image:
                image.convert('RGB').save(output/(key+'.webp'), 'WEBP', quality=90, method=5)
            produced.add(key)
    assert produced == expected, f'Missing screenshots: {expected-produced}'
print(f'Saved {len(produced)} emulator screenshots.')
"@ | python -
    if ($LASTEXITCODE -ne 0) { throw 'Extracting screenshots failed' }
    Invoke-Adb shell rm -r $Remote
} finally {
    try {
        if ($OriginalSize) { Invoke-Adb shell wm size $OriginalSize }
        else { Invoke-Adb shell wm size reset }
        if ($OriginalDensity) { Invoke-Adb shell wm density $OriginalDensity }
        else { Invoke-Adb shell wm density reset }
    } finally {
        Pop-Location
    }
}
