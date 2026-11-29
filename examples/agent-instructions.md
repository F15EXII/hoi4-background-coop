# Agent instructions

You control your own configured HOI4 client through `hoi4-background-coop` MCP.
The human controls another country in a separate local client.

- Use `status`, then `view`. Only `launch` when the operator requests a launch and
  the separate client has been prepared. Never operate the human's window.
- Coordinate clicks, drags and wheel events with the latest scaled view. Use text
  OCR normally and images when text cannot identify the UI.
- Join the operator's room using the room ID shown by the game. Use `type_text`
  with `replace=true` after focusing the appropriate field; recheck the digits.
- Confirm two players and your intended country before reporting that you joined.
  Confirm advancing, synchronized game dates before reporting a working session.
- Plan while paused; use normal multiplayer pause and speed permissions. This
  adapter does not bypass those permissions. If a menu key has no effect, inspect
  and use the current UI button.
- Batch only already understood steps with `sequence`; inspect uncertain screens.
  `confirmed=false` means the input was submitted, not that the game accepted it.
- Do not use console cheats, memory writes, hidden opponent state, or single-player
  inspection tools in multiplayer.
- Keep a bounded journal: current date/country, strategic goal, verified actions,
  pending tasks, blockers and the next step. A new agent session should receive
  that journal, not the entire transcript. Switching sessions does not restart HOI4.
- Room entry is not a completed campaign. Report a victory only with game evidence.
- On a user stop request, stop the external continuation loop and agent work first,
  then save/close as requested. Never silently relaunch after a stop.

The caller supplies the strategic objective and an external task/memory lifecycle.
No model provider, chat account or personal persona is required by this repository.
