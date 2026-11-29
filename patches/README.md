# External steamemu compatibility patches

Upstream: https://github.com/partyessenist/steamemu

Patch baseline: `v0.1.0`, commit
`cccbfa78ca13f868f74910ea1d2918598965fba2`.
Metadata is retained in [upstream.json](upstream.json).

Only original patch contributions and minimal context are distributed here.
The upstream source tree, SDK, third-party dependencies and built DLLs are not
included. Inspect upstream terms before obtaining, using or redistributing them;
this repository's MIT license does not relicense those components.

## Changes

- `0001-lobby-instance-flag.patch`: creates the Chat-type room ID with
  `k_EChatInstanceFlagLobby`, so `CSteamID::IsLobby()` recognizes it. In the live
  experiment this changed the displayed room ID from zero to a nonzero value,
  after which the independent agent client joined the private room.
- `0002-legacy-gameserver-init.patch`: exports the old
  `SteamInternal_GameServer_Init` required by the tested HOI4 executable. The old
  Steam port argument is discarded; game and query ports retain their positions.

## Build

Supply a clean upstream checkout at the pinned commit and your own SDK headers.
From an x64 MSVC developer PowerShell with CMake and Ninja available:

```powershell
.\scripts\build-steamemu.ps1 `
  -UpstreamDirectory 'C:\work\steamemu' `
  -SteamworksSdk 'C:\work\SteamworksSDK' `
  -ApplyPatches
```

Both patches are checked before either is applied. The build directory is under
the supplied upstream checkout; original source changes are visible in its Git diff.
Use a dedicated checkout for this purpose.

The original successful build used MSVC 14.44 and SDK 10.0.26100.0. A GNU/MinGW
attempt failed in the tested game; a successful compile alone is not sufficient
to prove C++ interface ABI compatibility. The successful MSVC DLL's original
experiment SHA256 was
`f8dc8977dc1bf2ac07313041ee2fb53777463e4fbc5ed70eb608e7c1ccbfe68f`.
This is an evidence fingerprint, not a promise of reproducible byte-identical builds.

Install your locally built `steam_api64.dll` only in the prepared test copies.
The local compatibility setup does not connect to normal Steam matchmaking.
