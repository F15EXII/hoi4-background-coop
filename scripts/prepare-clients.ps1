param(
    [Parameter(Mandatory=$true)][string]$GameDirectory,
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [string]$CompatibilityDll
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $GameDirectory).Path.TrimEnd('\')
$output = [IO.Path]::GetFullPath($OutputDirectory).TrimEnd('\')
if (!(Test-Path -LiteralPath (Join-Path $source 'hoi4.exe'))) { throw 'Source must contain hoi4.exe.' }
if ($output -eq $source -or $output.StartsWith($source + '\', [StringComparison]::OrdinalIgnoreCase) -or $source.StartsWith($output + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a separate output directory outside the game installation.'
}
if (Test-Path -LiteralPath $output) { throw 'Output already exists; choose a new directory. No files were overwritten.' }
if ($CompatibilityDll) {
    $compat = (Resolve-Path -LiteralPath $CompatibilityDll).Path
    if ([IO.Path]::GetFileName($compat) -ne 'steam_api64.dll') { throw 'Compatibility DLL must be steam_api64.dll.' }
}
# This script only creates new files/junctions; it never removes or moves files.
New-Item -ItemType Directory -Path $output | Out-Null
foreach ($role in @('agent','host')) {
    $roleRoot = Join-Path $output $role
    $game = Join-Path $roleRoot 'game'
    $userdata = Join-Path $roleRoot 'userdata'
    New-Item -ItemType Directory -Path $game,$userdata | Out-Null
    foreach ($entry in (Get-ChildItem -LiteralPath $source)) {
        $destination = Join-Path $game $entry.Name
        if ($entry.PSIsContainer) {
            # Assets are linked and treated as read-only by this adapter.
            New-Item -ItemType Junction -Path $destination -Value $entry.FullName | Out-Null
        } else {
            Copy-Item -LiteralPath $entry.FullName -Destination $destination
        }
    }
    $launcherPath = Join-Path $game 'launcher-settings.json'
    $settings = Get-Content -LiteralPath $launcherPath -Raw | ConvertFrom-Json
    $settings | Add-Member -NotePropertyName gameDataPath -NotePropertyValue ($userdata -replace '\','/') -Force
    $settings | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $launcherPath -Encoding utf8
    '{"enabled_mods":[],"disabled_dlcs":[]}' | Set-Content -LiteralPath (Join-Path $userdata 'dlc_load.json') -Encoding utf8
    @'
language="l_english"
graphics={
 size={ x=1280 y=720 }
 min_gui={ x=1280 y=720 }
 fullScreen=no
 borderless=no
 max_refresh_rate=60
}
master_volume=0.000000
corner_scrolling=no
'@ | Set-Content -LiteralPath (Join-Path $userdata 'settings.txt') -Encoding utf8
    if ($CompatibilityDll) {
        Copy-Item -LiteralPath $compat -Destination (Join-Path $game 'steam_api64.dll') -Force
        $account = if ($role -eq 'agent') { 900119502 } else { 900119501 }
        $storage = ($userdata -replace '\','/')
        @"
account_id=$account
persona_name=HOI4Coop-$role
app_id=394360
save_path=$storage/steamemu-storage
log_file=$storage/steamemu.log
log_level=info
[overlay]
enabled=0
[net]
listen_port=0
discovery_address=239.198.7.45
discovery_port=49184
"@ | Set-Content -LiteralPath (Join-Path $game 'steamemu.ini') -Encoding ascii
    }
}
$config = @{client_exe=(Join-Path $output 'agent/game/hoi4.exe') -replace '\','/';desktop='HOI4BackgroundCoop';min_free_commit_gb=2}
$config | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $output 'agent-config.json') -Encoding utf8
Write-Output "Prepared copies. Agent config: $(Join-Path $output 'agent-config.json')"
Write-Output "Human host executable: $(Join-Path $output 'host/game/hoi4.exe')"
Write-Output 'No game was launched. Linked asset directories depend on the original installation.'
