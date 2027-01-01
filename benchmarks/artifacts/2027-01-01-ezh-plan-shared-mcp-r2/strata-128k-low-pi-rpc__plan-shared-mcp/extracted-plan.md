## Goal

Replace the one-off `[spannercg]` section with a unified, declarative `shared MCP` subsystem: one server registry declared in `config.toml` (global) and `.ezh.toml` (project), filtered by profiles/tags, passed to every ACP agent in `session/new` `mcpServers` (and re-applied on `/clear`), and printable for PTY/external/RPC agents via `ezh mcp config` — with strict enable/disable semantics, deterministic ordering, secret hygiene, worktree-safe cwd behavior, and an `offline` guard. Stage 2 (optional) adds a local multiplexer with auditing and permission gating.

Existing behavior that must not regress (all currently implemented and tested):

- `config.SpannerCG` (`Enabled *bool`, `Command`, `Env`, `Tools`), `IsEnabled()`, `MCPCommand()` (default `["spannercg", "serve", "--mcp"]`), `MCPEnv()` (`Tools` → `SPANNERCG_MCP_TOOLS` unless `env` already has it), `config.ResolveSpannerCG` (project `enabled`/`command`/non-empty `tools` win; `env` maps merge, project keys win) — `internal/config/config.go`.
- `Session.agentMCPServers()` (`internal/server/spannercg.go`): single `spannercg` `acp.MCPServer`, env sorted by name, `nil` when disabled.
- `startACPAgent` (`internal/server/acp.go`) computes `mcpServers := s.agentMCPServers()`, stores it immutably on `acpAgent.mcpServers`, passes it to `cli.NewSessionDetailed(ctx, dir, mcpServers...)`; `clearSession` (`/clear`) reuses the snapshot and never re-reads config.
- `acp.Session.NewSessionDetailed` (`internal/acp/client.go`) normalizes `nil` `Args`/`Env` to `[]string{}`/`[]MCPEnvVar{}` and sends `mcpServers` with no `type` field.
- `ezh mcp config --server ezh|spannercg|all` (`cmd/ezh/main.go` `mcpConfigCmd`): `--server ezh` default output byte-for-byte stable; `--server spannercg` prints even when disabled and works without a session; `--server all` adds `spannercg` only when enabled; `--client antigravity|agy` behavior preserved (`cmd/ezh/main_test.go` pins these).
- `DisallowUnknownFields` strict TOML in `config.Load`/`config.LoadProject`.

## Non-Goals

- ezh never starts, sandboxes, or edits another agent's MCP config. Servers are spawned by the MCP consumer (ACP agent or external agent) itself; `ezh mcp config` only prints snippets (hard rule, `AGENTS.md`).
- No network sandboxing in Stage 1 (ezh cannot enforce it for processes it does not spawn; see `offline` guard below and Stage 2).
- No changes to the Claude IDE WebSocket bridge (`internal/agent/ide.go`) or `internal/mcp/bridge.go` tool surface.
- No per-session config files: sessions have no on-disk config; session-level knobs are env vars only.

## 1. Configuration schema (Stage 1)

New section in **both** `config.toml` and `.ezh.toml` (typed, validated, strict):

```toml
[mcp]
offline = false        # strict guard: pass no MCP servers to agents, print empty snippets
profile = ""           # default profile name; empty = no filtering (all enabled servers)

[mcp.profiles]
minimal = ["git", "db"]        # named selectors: server names and/or tags; "*" = all

[mcp.servers.<name>]           # <name> = wire name sent to agents
enable  = true                 # *bool; unset = disabled (opt-in, same rule as [spannercg] enabled)
command = ["some-cmd", "serve", "--mcp"]   # full argv array, never a shell string; required when enabled
env     = { KEY = "value" }    # supports ${VAR} and ${VAR:-fallback} expansion at render time
tags    = ["search", "spanner"]  # free-form labels used by profiles
```

Precedence and merge rules (mirror `ResolveSpannerCG` semantics, generalized):

- **Server entries:** project `[mcp.servers.<name>]` overrides global field-by-field per server (`enable` wins when set, `command` wins when non-empty, `env` maps merge with project keys winning); a server may exist in only one layer per name after merge.
- **Profiles:** project `[mcp.profiles]`/`[mcp] profile` win over global. Profile selection per agent resolves in order: `EZH_MCP_PROFILE` env (session-wide override) → `[agents.policies.<name>] mcp_profile` (new field on `config.Policy`, resolved through the existing identity mechanism `Session.makePolicy` → `config.PolicyForProject`, `internal/server/policy.go`) → project `[mcp] profile` → global `[mcp] profile` → **no filtering** (all enabled servers pass; this is what keeps `[spannercg]`-only configs byte-identical).
- **Filtering:** a server is selected when its name or any of its `tags` appears in the selected profile's list (profile lists may come from `[mcp.profiles.<name>]` or be inline); `"*"` selects everything. Unknown names/tags in a profile are validation errors (typo protection, consistent with `DisallowUnknownFields`); empty profile = no filter.
- **Offline:** `[mcp] offline = true` or `EZH_MCP_OFFLINE=1` → ACP gets `mcpServers: []` (existing normalization guarantees `[]`, never `null`); `ezh mcp config --server spannercg|all|<name>` prints an empty `mcpServers` with a stderr note; `--server ezh` is unaffected (the ezh bridge is a local Unix socket, not outbound). This is an *advertising-time* guard only — documented limitation: ezh does not spawn servers, so it cannot sandbox their network (Stage 2 multiplexer can, by spawning with a sanitized env).
- **Env expansion:** `${VAR}`/`${VAR:-fallback}` is expanded at render time (ACP wire and `ezh mcp config` output) from the ezh process env, never at TOML parse time. Unset var without fallback expands to empty (documented). Expanded values are never written to the journal (`agent.Entry.Detail`) or chat transcript.
- **Secret hygiene:** `.ezh.toml` is committed → secrets must be `${VAR}` references resolved from the environment; literal values belong in `$EZH_HOME/config/config.toml` (dotfiles). Documented rule; optional `ezh doctor` lint is a follow-up (open question Q4).
- **Determinism:** servers sorted by name everywhere (wire array order, snippets — `encoding/json` already sorts map keys, error messages, `ezh mcp config --server all`); env vars sorted by name (already done in `agentMCPServers`).
- **Validation (extend `config.validate`/`LoadProject` checks, reuse `validateSpannerCG` patterns):** non-empty server names; `command` required and non-empty argv[0] when `enable = true`; blank env keys rejected; unknown `[mcp]` keys rejected by `DisallowUnknownFields`; duplicate/ambiguous `[spannercg]` + `[mcp.servers.spannercg]` (see migration).

### Migration from `[spannercg]`

- `[spannercg]` stays parseable in both files (keep `Config.SpannerCG`/`Project.SpannerCG` as deprecated parse-only fields) — no hard break for existing users, including this repo's committed `.ezh.toml` (`[spannercg] enabled = true`).
- Synthesis: when `[mcp.servers.spannercg]` is absent, `[spannercg]` becomes a synthetic resolved server `spannercg`: `enable` ← `Enabled`, `command` ← `MCPCommand()` default, `env` ← `MCPEnv()` (so `tools` → `SPANNERCG_MCP_TOOLS` with the existing precedence), `tags = ["spanner"]`.
- If both `[spannercg]` (any field set) and `[mcp.servers.spannercg]` exist → validation error naming both sections (no silent double-definition).
- `config.ResolveSpannerCG` is deleted once its two callers (`internal/server/spannercg.go`, `cmd/ezh/main.go`) move to the new resolver; `internal/config/spannercg_test.go` cases are re-expressed against the new resolver (precedence and copy-isolation rules must be preserved exactly).

## 2. Isolation & safety guards

- **Worktree/cwd:** MCP servers are spawned by the consuming agent with the agent's cwd. For `--worktree` agents that cwd is already the isolated worktree dir from `Session.createWorktree`/`worktreeDir` (`internal/server/agents.go`: `Paths.State/worktrees/<SanitizeName(session)>/<slug>`), passed to `NewSessionDetailed(ctx, dir, …)`. No new mechanism in Stage 1; the plan adds a test asserting the worktree `dir` and the shared `mcpServers` travel together in one `session/new`, and documents that repo-root-relative server assets (e.g. SpannerCG's `spannercg.json`) may not resolve inside worktrees.
- **Core goroutine:** the resolved registry is computed once per session at startup where `config.LoadProject(s.dir)` already runs (`internal/server/session.go`), off the core loop, and stored immutably on `Session`; `agentMCPServers` becomes a pure filter over it. `startACPAgent` already runs off core (`serveAgentRequests`, `internal/server/agents.go`), and `/clear` keeps using the immutable `acpAgent.mcpServers` snapshot — config files are never read on the session goroutine after startup (unchanged invariant from task 23).
- **Parallel startup races:** two agents starting concurrently only read immutable session state; per-agent profile filtering is a pure function (no shared mutable state). A `-race` test starts two ACP agents in parallel and checks both `session/new` payloads.
- **Writes:** everything ezh writes stays under `config.Paths` (`EZH_HOME`): snippets go to stdout only, journal stays `state/agents/<id>.jsonl`, never other agents' config files (hard rule; `ezh mcp config` prints snippets for humans to merge).
- **No shell:** `command` is always an argv array; no string is ever joined into a shell (matches `SpannerCG.MCPCommand` and the `internal/db` CLI rule).
- **Offline:** as above; plus the standing rule that ezh has no telemetry anywhere.

## 3. Stage 1 (MVP) vs Stage 2

**Stage 1 (this task, required):**

1. Unified `[mcp]` config: schema, merge, validation, `[spannercg]` synthesis + conflict error.
2. Profile/tag filtering + `offline` guard + `${VAR}` env expansion (pure functions in `internal/config`).
3. ACP wiring: `session/new` `mcpServers` from the resolved set at agent startup, immutable snapshot re-applied on `/clear`; backwards-compatible byte-identical behavior for `[spannercg]`-only configs.
4. `ezh mcp config` rendering: keep `--server ezh|spannercg|all` byte-for-byte; generalize to `--server <name>` for any configured server (prints even when disabled, mirroring `spannercg`), apply profile filtering when `--agent <name>` matches a policy with `mcp_profile`, add `--profile <name>` override; `--client antigravity|agy` paths unchanged.

**Stage 2 (optional, stubs only — not part of acceptance here):**

- **S2.1 Multiplexer:** a local MCP server ezh itself spawns (stdio child, or `127.0.0.1` + random token following the `internal/agent/ide.go` Claude-bridge precedent) that fans out to the declared shared servers, reusing the official go-sdk already vendored for `internal/mcp/bridge.go`. One consumer process per agent; servers spawned by ezh with sanitized env.
- **S2.2 Auditing & gating:** every proxied `tools/call` journaled to `state/agents/<id>.jsonl`; per-server `allow/ask/deny` via the existing `rpc.Middleware` policy engine (`internal/server/policy.go`).
- **S2.3 Lifecycle/health:** start-on-first-use, restart-on-crash, idle timeout, `:mcp` status line.
- **S2.4 True offline:** with ezh spawning servers, `offline` becomes enforceable (no proxy env vars, deny-by-default egress at spawn); `pi` RPC consumption: `internal/pirpc` has no MCP plumbing today (`piRPCAgent` carries no servers), so `pi` would consume the multiplexer through its own MCP config file — printed as a single `ezh-shared` snippet via `ezh mcp config --server shared` (ezh still never edits pi's config).
- **S2.5 Per-agent launch flags** `--mcp-profile` on `:agent`/`ezh agent run|acp|rpc` if Q1 is answered "yes" (needs `proto`/core request plumbing).

## 4. Subtask breakdown (ordered, PR-sized)

### S1.1 — `[mcp]` config schema, merge, `[spannercg]` synthesis, validation

- **Files:** new `internal/config/mcp.go`; edits to `internal/config/config.go` (`Config.MCP`, `Project.MCP` fields; `Policy.MCPProfile string \`toml:"mcp_profile"\``; wire validation into `validate` and `LoadProject`; keep `SpannerCG` parse-only, delete `ResolveSpannerCG` callers' section last — see S1.3); tests in new `internal/config/mcp_test.go` + migrated `internal/config/spannercg_test.go`.
- **Contract (indicative signatures, package `config`):**
  - `type MCPServerDef struct { Enable *bool; Command []string; Env map[string]string; Tags []string }` (toml tags `enable`, `command`, `env`, `tags`); `type MCPConfig struct { Servers map[string]MCPServerDef; Profiles map[string][]string; Profile string; Offline bool }` (toml `mcp`).
  - `type MCPServerResolved struct { Name string; Command []string; Env map[string]string; Tags []string }`.
  - `func ResolveMCPServers(global, project MCPConfig, globalSpanner, projectSpanner SpannerCG) ([]MCPServerResolved, error)` — merge + synthesis + validation; result sorted by name; every returned slice/map is a fresh copy (copy-isolation like `MCPCommand`/`MCPEnv`).
- **Boundaries:** no consumer changes yet (package compiles and is unit-tested only); no CLI changes; `[spannercg]` still functions exactly as before via the *existing* `ResolveSpannerCG` until S1.3.
- **Tests:** `go test ./internal/config` (plus `CGO_ENABLED=0` via `make test-pure`): defaults (no `[mcp]` → empty registry), unknown-key rejection, enable/disable matrix, per-server field precedence, env map merge with project keys winning, synthesis of `[spannercg]` (incl. `tools`→`SPANNERCG_MCP_TOOLS` precedence), both-sections conflict error, blank env keys, empty `command[0]`, profile name/tag validation errors, deterministic sorted output.
- **Merge order:** first.

### S1.2 — Profile selection, offline guard, `${VAR}` expansion

- **Files:** `internal/config/mcp.go`; tests `internal/config/mcp_test.go`.
- **Contract:**
  - `func SelectMCPServers(servers []MCPServerResolved, profiles map[string][]string, profile string, offline bool) []MCPServerResolved` — empty profile → all; `"*"` → all; otherwise name-or-tag match via `[mcp.profiles]` expansion; `offline` → empty result.
  - `func ResolveProfile(envProfile, policyProfile, projectProfile, globalProfile string) string` — documented precedence, empty = unset.
  - `func ExpandEnvValue(value string, lookup func(string) (string, bool)) string` — `${VAR}` / `${VAR:-fallback}`; plus a registry-level expand helper applying it to `command` argv and `env` values.
- **Boundaries:** pure functions only; no TOML parsing changes; no server/CLI wiring.
- **Tests:** table-driven selection (names, tags, profiles map, `"*"`, unknown refs already rejected in S1.1), offline, precedence chain, expansion (set/unset/fallback, `$` literals untouched), copy-isolation of results.
- **Merge order:** second (depends on S1.1).

### S1.3 — Server wiring: resolved registry, ACP `session/new` + `/clear` snapshot

- **Files:** rename/rewrite `internal/server/spannercg.go` → `internal/server/mcp.go`; `internal/server/session.go` (`Options`: replace `SpannerCG config.SpannerCG` with `MCP config.MCPConfig`; `Session`: add immutable resolved-registry field populated next to `config.LoadProject(s.dir)`; `EZH_MCP_PROFILE`/`EZH_MCP_OFFLINE` read once at startup); `internal/server/acp.go` (`startACPAgent` calls the new `agentMCPServers(agentIdentity)`, snapshot stored on `acpAgent.mcpServers` unchanged; `clearSession` untouched); `cmd/ezh/main.go` (`serveCmd` passes `cfg.MCP` instead of `cfg.SpannerCG`); delete `ResolveSpannerCG` usage; tests: `internal/server/spannercg_test.go` → `internal/server/mcp_test.go`, `internal/server/acp_test.go` helpers (`newTestSessionWith`, fake agent `TestACPServerHelperProcess` with `GO_WANT_SERVER_ACP=1` / `EZH_TEST_ACP_MCP_FILE` recorder) reused as-is.
- **Contract:** `func (s *Session) agentMCPServers(identity string) []acp.MCPServer` — pure over immutable session state; profile via `Session.makePolicy(identity)`-style lookup of `Policy.MCPProfile` (exact-name match, same identity rules as the policy engine); env sorted by name; wire shape unchanged (`acp.MCPServer{Name, Command, Args, Env}`, no `type`, arrays never null — guaranteed by `NewSessionDetailed`).
- **Boundaries:** no PTY/RPC consumption changes (they use printed snippets); no new Core API methods; no proto changes; journal entries never contain expanded env values.
- **Tests:** migrate `TestACPAgentSpannerCGMCPServers` (all existing cases must produce byte-identical `session/new` payloads via `EZH_TEST_ACP_MCP_FILE`); add: profile filtering per agent identity, `EZH_MCP_PROFILE` override, offline → `mcpServers: []`, project `.ezh.toml` override, `${VAR}` expansion on the wire, `/clear` re-sends the snapshot (`TestACPClearPromptClearsTranscript` extension), two parallel ACP agents under `go test -race ./internal/server`, worktree `dir` + servers in one `session/new`.
- **Merge order:** third (depends on S1.1+S1.2).

### S1.4 — `ezh mcp config` rendering + backwards compatibility

- **Files:** `cmd/ezh/main.go` (`mcpConfigCmd`: keep `--server ezh|spannercg|all` semantics exactly; add `--server <name>` for any configured server — printed regardless of `enable`, mirroring `spannercg`; apply `SelectMCPServers` with profile from `--profile` flag or `--agent` policy lookup; `--server all` = `ezh` + enabled+filtered servers; offline → empty `mcpServers` + stderr note except `--server ezh`; usage line and `ezh` help text update); `cmd/ezh/main_test.go`.
- **Contract:** CLI-only; JSON output shape unchanged (`{"mcpServers": {name: {command, args, env?}}}`, `encoding/json` map-key sorting keeps it deterministic); exit codes unchanged (0/1/2).
- **Boundaries:** never writes to any file; no `--client agy` behavior change (`agy mcp add …` and the JSON block paths stay); works without a running session for non-`ezh` servers (as today).
- **Tests:** existing byte-exact cases stay green (`--server ezh` default snippet, `--server spannercg` without session, `--server all` with disabled project override, antigravity client, `unknown server` exit 2, `command = [""]` exit 1); new: `--server <name>` for a custom server, `--profile`, `--agent` policy profile filtering, offline behavior.
- **Merge order:** fourth; may run parallel with S1.3 after S1.2 (it consumes only `internal/config`).

### S1.5 — Docs, tracker, repo `.ezh.toml` migration

- **Files:** `docs/agents.md` (new `[mcp]` section + migration note; edit in place — `docs/AGENTS.md` shares its inode), `docs/ARCHITECTURE.md` (§4.1 SpannerCG paragraph generalized, §11 config rules, §12 CLI list), root `AGENTS.md` (SpannerCG bullet → shared MCP), `docs/tasks/24-shared-mcp.md` (this file), `docs/tasks/README.md` (add row 24, update counts), and — **only with explicit user approval** — this repo's `.ezh.toml` (`[spannercg] enabled = true` → `[mcp.servers.spannercg] enable = true`).
- **Tests:** `make check` (`vet` + CGO `go test ./...` + `CGO_ENABLED=0 -tags notreesitter`) and `gofmt -l .` clean; `make size-check` (≤ 15,728,640 bytes; no new dependencies — go-sdk already used by `internal/mcp`).
- **Merge order:** last.

### Stage 2 stubs (high-level, ordered after Stage 1 ships)

- **S2.1** `internal/mcpx` multiplexer skeleton (spawn model, fan-out, one consumer process per agent). Depends: S1.3.
- **S2.2** Request auditing + `rpc.Middleware`-style per-server gating + journal integration. Depends: S2.1.
- **S2.3** Lifecycle/health (start-on-use, restart, idle timeout) + `:mcp` status. Depends: S2.1.
- **S2.4** Enforceable `offline` (sanitized spawn env) + `ezh mcp config --server shared` snippet for `pi`/RPC consumers. Depends: S2.1, S2.2.
- **S2.5** `--mcp-profile` launch flags (proto/core plumbing) if Q1 = yes. Depends: S1.3.

## 5. Risks & pitfalls

1. **Backwards-compat regressions are the top risk.** Three byte-level contracts must stay identical: `--server ezh` snippet, `session/new` payload for `[spannercg]`-only configs (no `type` field, `args`/`env` never null, env sorted), and `ResolveSpannerCG` precedence/copy-isolation. Mitigation: migrate `spannercg_test.go`/`main_test.go` cases *before* deleting old code; run them unmodified first.
2. **TOML validation regressions.** `DisallowUnknownFields` means a typo in `[mcp]` hard-fails session start; every new key needs a test, and the `[spannercg]`+`[mcp.servers.spannercg]` conflict must error, not merge silently.
3. **Non-determinism.** Go map iteration order is random: registry, profile expansion, snippets and error messages must all sort by name; env already sorts in `agentMCPServers` — keep it.
4. **Worktree/cwd mismatch.** Agents in `Paths.State/worktrees/...` cwds may not find cwd-relative server assets (`spannercg.json`); document, don't auto-fix in Stage 1.
5. **Context bloat on 35B local models.** Every extra server adds tool schemas to the agent prompt; profiles exist precisely for this — default docs should recommend small profiles for local models; never enable servers by default implicitly.
6. **Parallel startup races.** Two `startACPAgent` calls resolving config concurrently would race on shared state — avoided by computing the registry once at session start and keeping filtering pure; guard with `-race`.
7. **Secret leakage.** `${VAR}` expansion must never reach journal/chat/log lines; `.ezh.toml` literal secrets are only a documented rule in Stage 1 (lint is a follow-up).
8. **Migration edges:** `tools` → `SPANNERCG_MCP_TOOLS` precedence must mirror `MCPEnv` exactly; users with `[spannercg]` in global *and* project must keep current merge behavior after synthesis; this repo's own `.ezh.toml` must keep working untouched if the user declines migration.
9. **Offline over-promising.** Docs must state clearly that Stage 1 `offline` only controls what ezh advertises; sandboxing arrives with the Stage 2 multiplexer.

## Acceptance Criteria

- [ ] `[mcp.servers.*]`, `[mcp.profiles]`, `[mcp] profile/offline` parse and validate in `config.toml` and `.ezh.toml`; unknown keys error; merge/precedence matches the rules above.
- [ ] `[spannercg]` keeps working unchanged (including this repo's `.ezh.toml`); `[mcp.servers.spannercg]` + `[spannercg]` together is a validation error; `ResolveSpannerCG` removed with all callers migrated.
- [ ] ACP agents receive the profile-filtered server set in `session/new` and the identical immutable snapshot on `/clear`; disabled/offline → `mcpServers: []`; env sorted; worktree `dir` travels with the set.
- [ ] `ezh mcp config --server ezh|spannercg|all` output byte-for-byte unchanged for existing cases; `--server <name>`, `--profile`, and `--agent`-policy filtering work; snippets printed only, never written into other agents' files.
- [ ] Tests: `internal/config` unit suite, `internal/server` `-race` integration (fake ACP agent, `EZH_TEST_ACP_MCP_FILE`), `cmd/ezh` CLI tests; `make check` and `gofmt -l .` clean; `make size-check` within budget; no new dependencies.
- [ ] Docs updated in the same changes: `docs/agents.md` (in place), `docs/ARCHITECTURE.md`, root `AGENTS.md`, `docs/tasks/README.md`.

## Open design questions (need user decision before implementation)

1. **Per-agent CLI flag:** should `:agent`/`ezh agent run|acp|rpc --mcp-profile <name>` ship in Stage 1 (needs `proto`/core plumbing) or stay config/env-only until Stage 2 (S2.5)? Recommendation: defer to Stage 2.
2. **Unset-profile semantics:** confirm "empty profile = all enabled servers" (back-compat) vs. requiring an explicit profile once any server declares tags. Recommendation: keep back-compat, document.
3. **`[spannercg]` lifetime:** keep the compat shim indefinitely, or add a deprecation notice (e.g. in `ezh doctor`) with a removal milestone? Recommendation: shim + `ezh doctor` note, no removal date.
4. **Secret enforcement:** docs-only rule for `.ezh.toml`, or an `ezh doctor` lint flagging literal-looking secrets in project `[mcp.servers.*.env]`? Recommendation: docs now, lint later.
5. **`--server all` + profiles:** should `ezh mcp config --server all --agent <name>` filter by that agent's policy profile, or always print all enabled servers? Recommendation: filter when `--agent` is given.
6. **ACP policy identity for `mcp_profile`:** exact agent-id match (`kimi-acp-1`) is what `PolicyForProject` does today; should preset-name keys (`[agents.policies.kimi]`) also apply to ACP agents? Recommendation: exact match in Stage 1, revisit with task 19.
7. **Project-forced profiles:** allow committed `.ezh.toml` to set `[mcp] profile` (affects every agent on the repo)? Recommendation: allow, but call it out in review.
8. **Stage 2 multiplexer transport:** stdio child process vs `127.0.0.1` + random token (Claude-bridge precedent in `internal/agent/ide.go`)? Decision needed before S2.1.

## Progress Log

- _Not started._ (Planning only; no files changed.)

---

### Notes on grounding (what I verified in the repo)

- Read in full: `AGENTS.md`, `docs/ARCHITECTURE.md` (§4.1 SpannerCG paragraph, §4.4, §11, §12, §14, §15), `docs/agents.md`, `docs/tasks/23-spannercg.md`, `docs/tasks/09-mcp-core-api-parity.md`, `docs/tasks/19-multi-agent-workspace.md`, `docs/tasks/README.md`, `internal/config/config.go`, `internal/config/paths.go`, `internal/server/spannercg.go`, `internal/server/acp.go`, `internal/server/policy.go`, `internal/mcp/bridge.go` (head), `Makefile`, `.ezh.toml`.
- Targeted greps confirmed: `acp.MCPServer`/`MCPEnvVar`/`NewSessionDetailed` normalization (`internal/acp/client.go:391-433`); `acpAgent.mcpServers` snapshot + `clearSession` reuse (`internal/server/acp.go`); `agentMCPServers` env sort (`internal/server/spannercg.go`); `Options.SpannerCG` and `config.LoadProject(s.dir)` (`internal/server/session.go:44,222`); `serveAgentRequests` off-core (`internal/server/agents.go:409`); `worktreeDir` under `Paths.State/worktrees/...` (`internal/server/agents.go:280-294`); `mcpConfigCmd` `--server` handling (`cmd/ezh/main.go:498-631`) and byte-exact CLI tests (`cmd/ezh/main_test.go`); fake-ACP test harness (`internal/server/acp_test.go`, `GO_WANT_SERVER_ACP=1`, `EZH_TEST_ACP_MCP_FILE`); `piRPCAgent` has no MCP field (`internal/server/pirpc.go`); **no `--offline`/network-deny code exists anywhere** (grep returned zero matches), so the offline guard is genuinely new design.
- Next free task number is 24 (tracker lists 01–23). No files were created or modified (read-only planning mode).
compact: started (threshold)
compact: done (115,409 -> 29,504 tokens)
