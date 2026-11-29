param(
    [Parameter(Mandatory=$true)][string]$UpstreamDirectory,
    [Parameter(Mandatory=$true)][string]$SteamworksSdk,
    [switch]$ApplyPatches
)
$ErrorActionPreference = 'Stop'
$source=(Resolve-Path -LiteralPath $UpstreamDirectory).Path
$sdk=(Resolve-Path -LiteralPath $SteamworksSdk).Path
$patchRoot=Join-Path (Split-Path -Parent $PSScriptRoot) 'patches'
if (!(Test-Path -LiteralPath (Join-Path $sdk 'public/steam/steam_api.h'))) { throw 'Supply your own Steamworks SDK headers.' }
if (!(Get-Command cl.exe -ErrorAction SilentlyContinue)) { throw 'Run from an x64 MSVC developer shell.' }
if ($ApplyPatches) {
    foreach ($name in @('0001-lobby-instance-flag.patch','0002-legacy-gameserver-init.patch')) {
        $patch=Join-Path $patchRoot $name
        & git -C $source apply --check $patch
        if ($LASTEXITCODE -ne 0) { throw "Patch does not apply cleanly: $name" }
    }
    foreach ($name in @('0001-lobby-instance-flag.patch','0002-legacy-gameserver-init.patch')) {
        & git -C $source apply (Join-Path $patchRoot $name)
        if ($LASTEXITCODE -ne 0) { throw "Patch failed: $name" }
    }
}
$build=Join-Path $source 'build-hoi4-msvc'
& cmake -S $source -B $build -G Ninja '-DCMAKE_CXX_COMPILER=cl.exe' '-DCMAKE_BUILD_TYPE=Release' '-DSTEAMEMU_ENABLE_OVERLAY=OFF' "-DSTEAMWORKS_SDK=$sdk"
if ($LASTEXITCODE -ne 0) { throw 'CMake configuration failed.' }
& cmake --build $build --target steam_api
if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
Write-Output "Built: $(Join-Path $build 'steam_api64.dll')"
