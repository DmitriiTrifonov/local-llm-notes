## Goal

Replace the SpannerCG-only special case with one declarative MCP server set shared by all agent kinds, resolved once per session into an immutable snapshot and consumed as:

1. ACP `session/new` `mcpServers` at agent startup and on `/clear` (existing path: `internal/server/acp.go` `acpAgent.mcpServers`, `acp.go:201`, `acp.go:244`, `clearSession` at `acp.go:866`, via `internal/acp/client.go` `NewSessionDetailed(ctx, cwd, ...MCPServer)`);
2. `ezh mcp config` snippets for PTY/external agents (`cmd/ezh/main.go` `mcpConfigCmd`, currently `--server ezh|spannercg|all`);
3. Stage 2 only: a local `127.0.0.1` multiplexer (see §4) — ezh launches servers itself, which Stage 1 deliberately does not.

SpannerCG stays supported through a compatibility synthesis (§2.4). ezh never edits another agent's config files and never writes outside `config.Paths` (`EZH_HOME`); all resolution and I/O stay off the `core` goroutine.

## 1. Configuration hierarchy and schema

### 1.1 Layers (precedence: session > project > global)

| Layer | Source | Loader (existing) | Notes |
|---|---|---|---|
| Global | `$EZH_HOME/config/config.toml` (`Paths.ConfigFile()`) | `config.Load` (`internal/config/config.go`) | Machine-local; the only place secrets may live. |
| Project | `<project>/.ezh.toml` | `config.LoadProject` (`internal/config/config.go`) | Committed; machine-state-free, never auto-created. |
| Session/task | In-memory only in Stage 1: `server.Options` override + `EZH_MCP_PROFILE` read by `ezh serve` before `server.New` | `internal/server/session.go` `Options`, `New` | No per-session TOML file in Stage 1 (open question Q1). |

`server.New` already calls `config.LoadProject(s.dir)` once and stores `s.project`. Stage 1 resolves the unified set exactly once in `New` (before any agent is published) into an immutable snapshot on the session (e.g. `s.mcpSnapshot []acp.MCPServer`, plus the resolved `config.MCPConfig` for `ezh mcp config` parity). `agentMCPServers()` (`internal/server/spannercg.go`) then reads only that snapshot, returning a fresh copy per call. This also makes `/clear` trivially safe: it already reuses the stored `a.mcpServers`; no code reads `s.project` or `s.opts.SpannerCG` after publication.

### 1.2 Schema (new, in `internal/config`)

```toml
# config.toml and .ezh.toml
[mcp]
enabled  = true          # *bool; nil = inherit, default false (fail-closed)
profile  = "default"     # string; nil/"" = no profile filter
offline  = false         # *bool; nil = inherit, default false

[mcp.servers.spannercg]
enabled = true           # *bool; nil = inherit from [mcp].enabled, else disabled
command = ["spannercg", "serve", "--mcp"]   # argv; argv[0] required, non-empty
env     = { KEY = "value" }                  # merged, project keys win
env_passthrough = ["API_KEY"]                # names copied from the process env at resolve time; values never stored
tags    = ["code-search"]
profiles = ["default", "code"]               # empty = visible only with no profile selected

[mcp.profiles.code]
servers = ["spannercg"]   # explicit names
tags    = ["code-search"] # plus any server whose tags intersect
```

`Config` gains `MCP MCPConfig \`toml:"mcp"\``; `Project` gains `MCP MCPConfig \`toml:"mcp"\``. New types in `internal/config/mcp.go`: `MCPConfig{Enabled *bool, Profile string, Offline *bool, Servers map[string]MCPServerDef, Profiles map[string]MCPProfile}`, `MCPServerDef{Enabled *bool, Command []string, Env map[string]string, EnvPassthrough []string, Tags []string, Profiles []string}`, `MCPProfile{Servers []string, Tags []string}`. Pointer `*bool` for `enabled`/`offline` is mandatory so "explicitly disabled in project" beats "enabled globally" — the same trick `SpannerCG.Enabled` and `Editor.Wrap` already use.

### 1.3 Merge and filtering rules

- **Per server, field-wise:** `Enabled`/`Offline` — higher layer's non-nil pointer wins; `Command` — higher layer's non-empty slice wins (copied); `Env` — maps merged key-wise, higher layer wins; `EnvPassthrough`/`Tags`/`Profiles` — higher layer's non-empty slice replaces. `[mcp]` `enabled`/`offline`/`profile` behave the same at the table level.
- **Effective enable:** `server.Enabled ?? [mcp].enabled ?? false`. An explicitly disabled server never appears, even in `--server <name>` snippet output? — No: explicit `--server <name>` prints the definition regardless of `enabled` (preserving today's `--server spannercg` behavior, `cmd/ezh/main.go:615`); `--server all` and ACP only include effectively-enabled servers.
- **Profiles/tags (context-bloat guard):** if no profile is selected, all effectively-enabled servers are included. If a profile is selected, a server is included iff its name is in `profiles.<p>.servers` or its `tags` intersect `profiles.<p>.tags`. Unknown profile name is a validation error at load (not silently empty). This lets local 35B models use a minimal profile (e.g. only `ezh`-adjacent, read-only servers) while keeping the full set for larger models.
- **Offline:** effective `offline = server.Offline ?? [mcp].offline ?? false`. Stage 1 semantics are *declarative filtering only*: when offline is true, servers with effective `offline == false` are excluded from the ACP list and from `--server all`. ezh launches nothing in Stage 1, so it cannot enforce egress — do not claim otherwise in docs. Real enforcement is Stage 2 (§4).
- **Deterministic ordering:** servers sorted by name (`sort.Strings`) for both ACP wire output and `mcpServers` JSON; env sorted alphabetically by name (existing pattern in `internal/server/spannercg.go`). Go map iteration must never leak into output.
- **Validation** (`validateMCP`, called from both `Config.validate` and `LoadProject`, mirroring `validateSpannerCG`): unknown keys already error via `DisallowUnknownFields` in both loaders; empty server name; empty `command[0]`; blank `env` keys; duplicate/blank entries in `env_passthrough`, `tags`, `profiles`, profile `servers`/`tags`; profile referencing itself is fine, but a selected profile name not defined in the merged set is an error. `MCPServerDef` gets `MCPCommand()`/`MCPEnv()` analogues of `SpannerCG.MCPCommand`/`MCPEnv` returning fresh copies.

### 1.4 Secrets

- `.ezh.toml` (project layer) must not carry secret values. Hard-reject in `LoadProject` only: `env` keys matching `(?i)(secret|token|password|api[_-]?key)` (open question Q2 — hard error vs warning).
- Use `env_passthrough` for secrets: names only, values read from the process environment at snapshot time. `ezh mcp config` snippets must **not** resolve passthrough values into the printed JSON (the agent resolves them from its own env); document that passthrough servers print without those vars.
- Secrets in global `config.toml` are the existing accepted pattern (see `Database` comment in `internal/config/config.go`: "Secrets should come from url_env or the CLI's own credential files").

### 1.5 Backwards compatibility / migration from `[spannercg]`

- `[spannercg]` (`SpannerCG`, `ResolveSpannerCG`, `MCPCommand`, `MCPEnv`, `validateSpannerCG`) is kept parsing in both files indefinitely. In Stage 1 a synthesis step converts the resolved legacy entry into an `MCPServerDef` named `spannercg`, with `tools` folded into `env` as `SPANNERCG_MCP_TOOLS` (existing `MCPEnv` precedence: explicit `env` wins). An explicit `[mcp.servers.spannercg]` then overrides field-wise on top of the synthesized definition; `[mcp]`-level `enabled`/`offline` do not override a legacy `enabled = true` unless the new layer also sets it (legacy `enabled` is treated as the server's own `Enabled` pointer).
- No file rewriting, no auto-migration: docs show the equivalent `[mcp.servers.spannercg]` form; users migrate manually. `ezh mcp config --server spannercg` and `--server all` keep byte-for-byte behavior for the default/ezh paths (existing `cmd/ezh/main_test.go` `TestMCPConfigSpannerCGAndAll`).

## 2. Isolation and safety guards

- **Worktree/cwd:** ACP agents already receive their worktree directory as `cwd` (`startAgentInWorktree` → `createWorktree` → `worktreeDir` under `Paths.State/worktrees/<session
