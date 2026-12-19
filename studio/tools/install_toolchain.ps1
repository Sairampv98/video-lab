<#
.SYNOPSIS
Restores the pinned video-lab toolchain from the offline bundle (no internet needed).

.DESCRIPTION
VERSIONS.lock.json pins every tool by version, sha256 and path; the programs and models themselves are the assets of
the GitHub release `toolchain-2026-12-19` (private repo Sairampv98/video-lab). Put the downloaded files in one folder
(with toolchain_manifest.json, also in the repo at studio/toolchain/) and run, from the repo checkout:

    powershell -ExecutionPolicy Bypass -File studio\tools\install_toolchain.ps1 -BundleDir <folder>

or fetch them with the GitHub CLI first:

    gh release download toolchain-2026-12-19 -R Sairampv98/video-lab -D <folder>

For every archive the script checks the sha256 against the manifest, extracts it with tar.exe (bsdtar) or
ZipFile.ExtractToDirectory into <root>/<dest>, then runs studio\tools\check_pins.py through the restored venv python
(expect `PIN OK: VERSIONS.lock.json (2026-12-19) matches this machine.`). Existing non-empty folders are skipped
unless -Force. The roots default to the manifest defaults (the owner's laptop layout); pass -StudioOut, -RepoRoot ...
to restore elsewhere - then re-pin the paths with check_pins.py --update (PINS.md) and review the diff.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File studio\tools\install_toolchain.ps1 -BundleDir "$env:USERPROFILE\Downloads\video-lab-toolchain"
#>
[CmdletBinding()]
param(
    [string]$BundleDir = "",
    [string]$StudioOut = "",
    [string]$RepoRoot = "",
    [string]$BlenderParent = "",
    [string]$FfmpegTools = "",
    [string]$NvmRoot = "",
    [string]$MingwRoot = "",
    [string]$PythonBase = "",
    [string]$TinsVideoSample = "",
    [switch]$Force,
    [switch]$SkipVerify,
    [switch]$SkipCheckPins,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'

if (-not $BundleDir) { $BundleDir = Join-Path $env:USERPROFILE 'Downloads\video-lab-toolchain' }
if (-not (Test-Path -LiteralPath $BundleDir)) {
    throw "Bundle folder not found: $BundleDir. Pass -BundleDir with the folder holding the release assets (gh release download toolchain-2026-12-19 -R Sairampv98/video-lab -D <folder>)."
}
$manifestPath = Join-Path $BundleDir 'toolchain_manifest.json'
if (-not (Test-Path -LiteralPath $manifestPath)) {
    $manifestPath = Join-Path $PSScriptRoot '..\toolchain\toolchain_manifest.json'
}
if (-not (Test-Path -LiteralPath $manifestPath)) { throw "toolchain_manifest.json not found in $BundleDir or studio\toolchain\." }
$m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json

$roots = @{}
foreach ($p in $m.roots.PSObject.Properties) { $roots[$p.Name] = [string]$p.Value.default }
if (-not $RepoRoot) { $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path }
$roots['repo'] = $RepoRoot
if ($StudioOut) { $roots['studio_out'] = $StudioOut }
if ($BlenderParent) { $roots['blender_parent'] = $BlenderParent }
if ($FfmpegTools) { $roots['ffmpeg_tools'] = $FfmpegTools }
if ($NvmRoot) { $roots['nvm_root'] = $NvmRoot }
if ($MingwRoot) { $roots['mingw'] = $MingwRoot }
if ($PythonBase) { $roots['python_base'] = $PythonBase }
if ($TinsVideoSample) { $roots['tins_video_sample'] = $TinsVideoSample }
if (-not ('System.IO.Compression.ZipFile' -as [type])) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
}
function Expand-Zip([string]$zip, [string]$dest) {
    $tar = Get-Command tar.exe -ErrorAction SilentlyContinue
    if ($tar) {
        & $tar.Source -xf $zip -C $dest
        if ($LASTEXITCODE -eq 0) { return }
        Write-Host "  tar.exe failed (exit $LASTEXITCODE), falling back to .NET ZipFile" -ForegroundColor Yellow
    }
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $dest)
}

Write-Host "video-lab toolchain bundle $($m.release) (lock $($m.lock_updated)), built $($m.built)"
Write-Host "bundle:   $BundleDir"
Write-Host "manifest: $manifestPath"
Write-Host ("roots:    " + (($roots.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join '  '))
$problems = @()
foreach ($a in $m.assets) {
    $zip = Join-Path $BundleDir ([string]$a.file)
    $base = [string]$roots[$a.root]
    $dest = if ([string]$a.dest) { Join-Path $base ([string]$a.dest) } else { $base }
    Write-Host ("`n== {0}  ->  {1}" -f $a.file, $dest)
    if (-not (Test-Path -LiteralPath $zip)) { Write-Host "  MISSING in bundle"; $problems += "$($a.file): missing"; continue }
    if (-not $SkipVerify) {
        $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLower()
        if ($hash -ne ([string]$a.sha256).ToLower()) {
            Write-Host "  SHA256 MISMATCH (got $($hash.Substring(0,16))..., manifest $(([string]$a.sha256).Substring(0,16))...)" -ForegroundColor Red
            $problems += "$($a.file): sha256 mismatch"
            continue
        }
        Write-Host "  sha256 ok ($($hash.Substring(0,16))...), $([math]::Round($a.bytes/1MB,1)) MB"
    }
    $existing = Get-Item -LiteralPath $dest -Force -ErrorAction SilentlyContinue
    if ($existing -and ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Write-Host "  exists as a link/junction ($($existing.LinkType)) - leaving it alone" -ForegroundColor Yellow
        continue
    }
    if ($existing -and -not $Force) {
        $present = $false
        if ($a.probe) {
            # assets that extract next to other folders (e.g. the two stable-audio models): the probe file proves it
            $present = Test-Path -LiteralPath (Join-Path $base ([string]$a.probe))
        } elseif ($existing) {
            $present = [bool](Get-ChildItem -LiteralPath $dest -Force -ErrorAction SilentlyContinue | Select-Object -First 1)
        }
        if ($present) { Write-Host "  already present - skipping (use -Force to overwrite)"; continue }
    }
    if ($DryRun) { Write-Host "  (dry run: would extract $($a.entries) entries)"; continue }
    $t0 = Get-Date
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Expand-Zip $zip $dest
    Write-Host ("  extracted {0} entries in {1:N0} s" -f $a.entries, ((Get-Date) - $t0).TotalSeconds)
}

if ($problems.Count) {
    Write-Host "`nPROBLEMS:" -ForegroundColor Red
    $problems | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
} else {
    Write-Host "`nExtraction finished without problems."
}
if ($DryRun) { exit 0 }

$py = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$check = Join-Path $PSScriptRoot 'check_pins.py'
if ($SkipCheckPins) { exit ([int]($problems.Count -gt 0)) }
if (-not (Test-Path -LiteralPath $py)) {
    Write-Host "No venv python at $py - run the script again after vl-venv-main.zip is extracted, or with -RepoRoot <checkout>." -ForegroundColor Yellow
    exit 1
}
Write-Host "`ncheck_pins.py:"
& $py -I $check
$rc = $LASTEXITCODE
if ($rc -eq 0) {
    Write-Host "`nToolchain restored: PIN OK." -ForegroundColor Green
    Write-Host "Note: studio\studio.env assumes STUDIO_OUT=D:/video-studio-out; check_pins.py reports any path that moved (re-pin with --update, PINS.md)."
} else {
    Write-Host "`ncheck_pins.py exited $rc - read its lines above (missing Chrome is expected on a new machine; install Chrome separately)." -ForegroundColor Yellow
}
exit $rc

