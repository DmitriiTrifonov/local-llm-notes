Read `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` and `AGENTS.md` in this worktree.

First write a concise checklist (5-15 lines: files to edit, exact change, tests) to `.plan.md` in the worktree root (do not commit `.plan.md`) and update it as you go.

This branch already includes **S1.1a and S1.1b** (`internal/config/mcp.go`, `internal/config/mcp_test.go`, `Config.MCP`/`Project.MCP`). Implement **Subtask S1.2** (server wiring: ACP passthrough, immutable snapshot, worktree dir) inside this worktree:

- New `internal/server/mcp.go` replacing `internal/server/spannercg.go` (remove `spannercg.go`), implementing `func (s *Session) agentMCPServers(dir, profile string) ([]acp.MCPServer, error)` calling `config.ResolveMCP` with `Expand: true`, `Workspace: dir`, `Profile: profile` (falling back to `s.opts.MCPProfile`), `Offline: s.opts.MCPOffline`, `Getenv: os.Getenv`. Sort servers and env entries by name; return nil/empty slice when none enabled.
- `internal/server/session.go`: add `MCP config.MCP`, `MCPProfile string`, `MCPOffline bool` to `Options` (keep `SpannerCG`).
- `internal/server/acp.go`: in `startACPAgent`, compute `mcpServers, err := s.agentMCPServers(dir, "")` **after** the worktree dir is known (`createWorktree`), fail fast on resolve error (do not publish/start agent), store the immutable snapshot on `acpAgent.mcpServers`, and log `mcp: <names>` (names only — never env values!) via `a.line` + names-only journal entry. Keep `clearSession` reusing only `a.mcpServers` (never re-reading config).
- `internal/server/agents.go`: update call sites if needed.
- `cmd/ezh/main.go`: wire `MCP: cfg.MCP`, `MCPProfile: os.Getenv("EZH_MCP_PROFILE")`, and `MCPOffline: os.Getenv("EZH_MCP_OFFLINE") == "1"` (or equivalent clean check) in `serveCmd` where `server.Options` is constructed.
- Rename/extend `internal/server/spannercg_test.go` → `internal/server/mcp_test.go`: keep all existing SpannerCG cases green (via `TestACPServerHelperProcess` + `EZH_TEST_ACP_MCP_FILE`, `GO_WANT_SERVER_ACP=1`), and add tests for: multi-server name ordering, profile filtering, offline exclusion, two agents in two worktrees asserting per-agent `cwd` and `{workspace}` expansion, and resolve error failing agent start.

**Out of scope for this PR:** per-agent `--mcp-profile` flag plumbing (`S1.3`), `ezh mcp config` / `doctor` changes (`S1.4`), and docs updates (`S1.5`).

Verify with:
- `go test -count=1 -race ./internal/server -run 'TestACPAgent.*MCPServers|TestACPClearPromptClearsTranscript'`
- `go test ./internal/server ./cmd/ezh`
- `go vet ./internal/server ./cmd/ezh`
- `CGO_ENABLED=0 go test -tags notreesitter ./internal/server`
- `gofmt -l internal/server cmd/ezh`

Remove `.plan.md` and commit your changes on this worktree branch when done (never commit or push to `main` or `master`).
