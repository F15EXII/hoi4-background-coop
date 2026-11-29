# Validation record

Date: 2026-11-29. Platform: Windows x64. Game: Operation Postern
`v1.19.5.0.7c6c`, vanilla checksum `c184`. Agent host: DSH.

## Original integrated prototype: live evidence

1. Started a separate agent game process with `STARTUPINFO.lpDesktop` explicitly
   set to a dedicated desktop. Verified desktop access and bound-window discovery.
2. Created a private room from the human client. Initially the game showed server
   ID zero and the agent received a connection timeout.
3. Found that steamemu constructed a Chat ID without the Steam SDK lobby instance
   flag. Patched that flag and supplied the legacy game-server initialization
   export required by HOI4. Built using MSVC 14.44 and Windows SDK 10.0.26100.0.
4. The human created a new private room. The game now displayed a nonzero room ID.
   DSH independently entered the ID in its own client and joined.
5. Both clients showed two distinct players. The human selected Brazil; the agent
   selected Germany and readied. Both loaded into the same game.
6. The human host briefly resumed time for synchronization acceptance. The host
   multiplayer tooltip showed both players at 1936-01-01 19:00, then both at
   1936-01-02 04:00. The paused top clock was 05:00; the tooltip heartbeat lagged
   the top clock by one game hour, equally for both players.
7. Peer latency in that game tooltip was observed at 127 ms and 59 ms. These are
   individual game-reported samples, not a latency distribution or model timing.
8. The user ended the experiment after successful entry/synchronization. Both
   clients, the DSH campaign turn/queue and the continuation process were stopped.

The agent was still doing opening research. No autonomous long campaign,
war against the USSR, Soviet capitulation or complete battle benchmark was verified.

## Extracted public package

The public package extracts the private-desktop GUI methods and replaces private
application configuration/transport dependencies with explicit config and the
official MCP SDK. It does not publish the old injection/console toolset or private
DSH/QQ control scripts.

Offline checks cover configuration, exact executable binding, input failure
cleanup, batch process-change detection, MCP initialization/tool discovery and
portable packaging. The compatibility patches are checked against the pinned
upstream source. No game is launched by the offline test suite.

The prepared-client script and renamed public package still need a complete
clean-machine installation-to-game acceptance run. Source-level extraction and
offline tests do not establish that every action works on every Windows setup.

## Useful next live acceptance

- Reproduce the two-seat join and synchronized dates from a clean checkout.
- Verify click/text/drag/wheel while the human continuously uses the foreground.
- Complete a meaningful economic opening without human game intervention.
- Measure model-to-action delay, token cost and useful actions per minute separately
  from the game's network latency.
- Qualify a sustained war before claiming autonomous strategic competence.

No private screenshots, raw chat transcripts, real account details or game saves
are included in this record.
