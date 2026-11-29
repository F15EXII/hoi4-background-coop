# Architecture

```mermaid
flowchart LR
    Human[Human] --> Host[Foreground host client]
    Agent[MCP host and model] --> MCP[GUI-only MCP adapter]
    MCP --> Private[Agent client on private Windows desktop]
    Host <-->|Local multiplayer compatibility layer| Private
    Private -->|Window capture and OCR| MCP
```

The adapter discovers processes by the configured executable's absolute path.
It then enumerates the configured private desktop and selects only a game window
owned by that PID. It does not choose a game by title alone.

Pointer inputs are derived from the latest scaled window image. The original
HOI4 workaround temporarily aligns the private game window with its desktop
cursor origin, posts window messages, then restores its position in `finally`.
Drag cleanup releases the button even after an intermediate failure. Wheel and
text input also target that bound window. No global input injection API is used.

The launcher is an ordinary Windows-user process on a private desktop, matching
the demonstrated LAN experiment. It is not an AppContainer, VM or permission
sandbox. Process identity and input separation should not be confused with
security isolation from an untrusted agent.

The small tool surface is intended to coexist with semantic game tooling. There
are no public single-player console probes, process-memory writes or opponent
state readers in this package. Those were different experiments and are outside
this release's multiplayer claim.

The agent host owns reasoning, goals, cost accounting, memory and session rotation.
A stage handoff should contain the current date/country, verified decisions,
pending work and a next action. The next model session continues the same game;
it does not launch another client. The stop path must stop external continuation
before canceling agent work and closing the requested game processes.

The steamemu patches are a separate external dependency integration. The lobby
flag fix makes its room ID satisfy the SDK's `IsLobby()` predicate. The legacy
initialization export adapts the old six-argument entry point to the newer one,
dropping the removed Steam port argument without shifting the remaining ports.
