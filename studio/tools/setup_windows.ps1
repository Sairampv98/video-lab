<#
Sets up video-lab on a Windows computer that has only this git clone. "Start video-lab.cmd" calls it when .venv is missing.
Downloads the pinned programs from this project's own GitHub release, checks each against studio/toolchain/toolchain_manifest.json,
unpacks them into one data folder, and writes the paths of this computer to studio/studio.local.env (never committed).
No administrator rights. Can be stopped and started again: finished parts are kept, a broken download goes on.

    powershell -ExecutionPolicy Bypass -File studio\tools\setup_windows.ps1 [-Data FOLDER] [-Yes] [-Only a.zip,b.zip] [-BundleDir FOLDER]
-BundleDir: a folder that already holds the zips; nothing is downloaded and nothing in it is deleted.
To remove everything: delete the data folder, .venv, studio\node_modules, studio\studio.local.env and studio\studio.local.cmd.
#>
param([string]$Data = "", [switch]$Yes, [string[]]$Only = @(), [string]$BundleDir = "", [string]$Manifest = "")
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$localEnv = Join-Path $repo 'studio\studio.local.env'
$unfinished = Join-Path $repo 'studio\setup.unfinished'
if (-not $Data -and (Test-Path -LiteralPath $unfinished)) { $Data = [System.IO.File]::ReadAllText($unfinished) }
if (-not $Data) {
    $Data = Join-Path $env:USERPROFILE 'video-lab-data'
    if (Test-Path -LiteralPath $localEnv) {
        $line = Get-Content -LiteralPath $localEnv | Where-Object { $_ -like 'STUDIO_OUT=*' } | Select-Object -First 1
        if ($line) { $Data = $line.Substring(11).Replace('/', '\') }
    }
}
if (-not $Manifest) { $Manifest = Join-Path $repo 'studio\toolchain\toolchain_manifest.json' }
$m = Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
# not needed to run: the C++ compiler and the original archives of the programs
$parts = @($m.assets | Where-Object { @('vl-mingw64.zip', 'vl-release-archives.zip') -notcontains $_.file })
$Only = @($Only | ForEach-Object { $_ -split ',' } | Where-Object { $_ })      # powershell -File passes a,b as one text
foreach ($o in $Only) { if (@($parts | ForEach-Object { $_.file }) -notcontains $o) { throw "-Only: there is no part named $o" } }
if ($Only.Count) { $parts = @($parts | Where-Object { $Only -contains $_.file }) }
$marks = Join-Path $Data 'setup'
$todo = @($parts | Where-Object { -not (Test-Path -LiteralPath (Join-Path $marks "$($_.file).done")) })
# a .venv or node_modules that this script did not make is left alone
$own = @{ 'vl-venv-main.zip' = '.venv'; 'vl-node-modules.zip' = 'studio\node_modules' }
$todo = @($todo | Where-Object { -not ($own[$_.file] -and (Test-Path -LiteralPath (Join-Path $repo $own[$_.file])) -and -not (Test-Path -LiteralPath (Join-Path $marks "$($_.file).begun"))) })

if ($todo.Count) {
    $sum = ($todo | Measure-Object -Property bytes -Sum).Sum; $gb = [math]::Round($sum / 1GB, 1); $need = [math]::Ceiling($sum * 3.5 / 1GB)
    Write-Host "video-lab needs $($todo.Count) parts: $gb GB to download, about $need GB on the disk."
    Write-Host "From: https://github.com/Sairampv98/video-lab/releases/tag/$($m.release)"
    Write-Host "Into: $Data (and .venv and studio\node_modules in this folder)"
    if (-not $Yes) { if ((Read-Host 'Download and set up now? [y/N]') -notmatch '^(y|yes)$') { Write-Host 'Nothing was changed.'; exit 3 } }
    New-Item -ItemType Directory -Force -Path $marks | Out-Null
    [System.IO.File]::WriteAllText($unfinished, $Data)      # Start video-lab.cmd comes back here while this file exists
    $free = (New-Object System.IO.DriveInfo ([System.IO.Path]::GetPathRoot($Data))).AvailableFreeSpace
    if ($free -lt $need * 1GB) { throw "Only $([math]::Round($free / 1GB, 1)) GB free on the drive of $Data; $need GB are needed. Choose another folder with -Data." }
}
$roots = @{ studio_out = $Data; repo = $repo; blender_parent = "$Data\programs"; ffmpeg_tools = "$Data\programs"; nvm_root = "$Data\programs"
            mingw = "$Data\programs\mingw64"; python_base = "$Data\programs\python"; tins_video_sample = "$Data\models\stable-audio" }
$n = 0
foreach ($a in $todo) {
    $n++; $file = [string]$a.file; Write-Host "`n[$n of $($todo.Count)] $file, $([math]::Round($a.bytes / 1MB)) MB"
    $dir = $BundleDir
    if (-not $dir) {
        $dir = Join-Path $marks 'dl'; New-Item -ItemType Directory -Force -Path $dir | Out-Null; $zip = Join-Path $dir $file
        if (-not ((Test-Path -LiteralPath $zip) -and (Get-Item -LiteralPath $zip).Length -eq $a.bytes)) {
            & curl.exe -fL --retry 5 --retry-delay 5 -C - -o $zip "https://github.com/Sairampv98/video-lab/releases/download/$($m.release)/$file"
            if ($LASTEXITCODE) { throw "The download of $file stopped (curl $LASTEXITCODE). Start again: it goes on where it was." }
        }
    }
    $zip = Join-Path $dir $file
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne [string]$a.sha256) {
        if (-not $BundleDir) { Remove-Item -LiteralPath $zip -Force -Confirm:$false }
        throw "$file is not the file the manifest names (sha256). It was not used. Start again to download it anew."
    }
    New-Item -ItemType File -Force -Path (Join-Path $marks "$file.begun") | Out-Null
    # one part at a time through install_toolchain.ps1, with -Force: it skips folders that are not empty, such as studio
    $one = Join-Path $marks 'one'; New-Item -ItemType Directory -Force -Path $one | Out-Null
    @{ release = $m.release; lock_updated = $m.lock_updated; built = $m.built; roots = $m.roots; assets = @($a) } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $one 'toolchain_manifest.json') -Encoding UTF8
    $link = Join-Path $one $file; if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link -Force -Confirm:$false }
    try { New-Item -ItemType HardLink -Path $link -Value $zip | Out-Null } catch { Copy-Item -LiteralPath $zip -Destination $link }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'install_toolchain.ps1') -BundleDir $one -RepoRoot $repo -StudioOut $roots.studio_out `
        -BlenderParent $roots.blender_parent -FfmpegTools $roots.ffmpeg_tools -NvmRoot $roots.nvm_root -MingwRoot $roots.mingw -PythonBase $roots.python_base `
        -TinsVideoSample $roots.tins_video_sample -Force -SkipVerify -SkipCheckPins | Where-Object { $_ -match 'extracted|MISSING|failed' }
    if ($LASTEXITCODE) { throw "$file could not be unpacked." }
    Remove-Item -LiteralPath $link -Force -Confirm:$false
    if (-not $BundleDir) { Remove-Item -LiteralPath $zip -Force -Confirm:$false }
    New-Item -ItemType File -Force -Path (Join-Path $marks "$file.done") | Out-Null
}

# the venvs remember where their Python was on the computer that packed them
$python = Join-Path $roots.python_base 'python.exe'
if (Test-Path -LiteralPath $python) {
    foreach ($p in @(@{ zip = 'vl-venv-main.zip'; dir = "$repo\.venv" }, @{ zip = 'vl-venv-manim.zip'; dir = "$Data\venvs\manim" }, @{ zip = 'vl-venv-moviepy.zip'; dir = "$Data\venvs\moviepy" })) {
        $cfg = Join-Path $p.dir 'pyvenv.cfg'
        if (-not ((Test-Path -LiteralPath $cfg) -and (Test-Path -LiteralPath (Join-Path $marks "$($p.zip).done")))) { continue }
        $text = Get-Content -LiteralPath $cfg | ForEach-Object {
            if ($_ -match '^home\s*=') { "home = $($roots.python_base)" } elseif ($_ -match '^executable\s*=') { "executable = $python" } elseif ($_ -match '^command\s*=') { "command = $python -m venv $($p.dir)" } else { $_ } }
        [System.IO.File]::WriteAllLines($cfg, [string[]]$text)
    }
}

# the paths of this computer: every line of studio.env that names a folder of the packing computer, with the new folder
$old = @(); foreach ($r in $m.roots.PSObject.Properties) { if ($roots.ContainsKey($r.Name)) { $old += , @([string]$r.Value.default, $roots[$r.Name].Replace('\', '/')) } }
$old = $old | Sort-Object { - $_[0].Length }
$out = @('# Paths of this computer, written by tools/setup_windows.ps1. Wins over studio.env. Not committed.')
foreach ($l in Get-Content -LiteralPath (Join-Path $repo 'studio\studio.env') -Encoding UTF8) {
    if ($l -notmatch '^([A-Z0-9_]+)=(.+)$') { continue }
    $k = $Matches[1]; $v = $Matches[2]
    foreach ($o in $old) { if ($v.StartsWith($o[0], [StringComparison]::OrdinalIgnoreCase)) { $out += "$k=$($o[1])$($v.Substring($o[0].Length))"; break } }
}
$bash = @("$env:ProgramFiles\Git\bin\bash.exe", "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($bash) { $out += "BASH_PATH=$($bash.Replace('\', '/'))" }
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($chrome) { $out += "CHROME_PATH=$($chrome.Replace('\', '/'))" } else { Write-Host "`nGoogle Chrome is missing: install it from https://www.google.com/chrome/ and start again. Pages cannot be filmed without it." }
[System.IO.File]::WriteAllLines($localEnv, [string[]]$out)
[System.IO.File]::WriteAllLines((Join-Path $repo 'studio\studio.local.cmd'), [string[]]@('@rem written by tools/setup_windows.ps1', "@set ""PATH=$Data\programs\nodejs;$Data\programs\ffmpeg\bin;%PATH%"""))
if (-not $Only.Count -and (Test-Path -LiteralPath $unfinished)) { Remove-Item -LiteralPath $unfinished -Force -Confirm:$false }
Write-Host "`nSet up. Paths of this computer: studio\studio.local.env"
exit 0
