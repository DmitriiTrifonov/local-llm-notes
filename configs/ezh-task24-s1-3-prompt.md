Read `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` and `AGENTS.md` in this worktree.

First write a concise checklist (5-15 lines: files to edit, exact change, tests) to `.plan.md` in the worktree root (do not commit `.plan.md`) and update it as you go.

This branch already includes **S1.1a, S1.1b (`6365444`) and S1.2 (`6228fef`)**. Implement **Subtask S1.3** (profile selection plumbing for ACP agents) inside this worktree:

- `internal/proto/proto.go`: add `MCPProfile string` with `json:"mcp_profile,omitempty"` to `AgentRunParams` (matching repo `snake_case` convention).
- `internal/core/agent.go`: add `MCPProfile string` to `AgentRequest`; parse `--mcp-profile <name>` in the `acp` branch (validate missing value → usage error); update `agentUsage`. Do NOT add `--mcp-profile` to `:agent rpc`.
- `internal/server/agents.go`: pass `MCPProfile` through the `MethodAgentACP` handler, queued-start drain, and `acpRun` call path into `startACPAgent`.
- `internal/server/acp.go`: pass `profile` into `s.agentMCPServers(dir, profile)` so precedence is: explicit `--mcp-profile` flag > `s.opts.MCPProfile` (`EZH_MCP_PROFILE`) > project `default_profile` > global `default_profile`.
- `cmd/ezh/agent.go`: add `--mcp-profile` flag to `agentACPCmd` and pass it in `AgentRunParams.MCPProfile`. Do NOT add `--mcp-profile` to `ezh agent rpc`.
- Focused tests:
  - `internal/core/agent_test.go` (or existing agent test file): `:agent acp --mcp-profile foo` parsing, missing-value usage error, and `:agent rpc --mcp-profile` rejected.
  - `internal/server/mcp_test.go`: server integration asserting explicit `--mcp-profile` overrides `Options.MCPProfile` and reaches recorded `session/new`, and unknown profile fails fast.
  - `cmd/ezh` CLI flag test if applicable.

**Out of scope for this PR:** `ezh mcp config` / `doctor` changes (`S1.4`), docs updates (`S1.5`), and `:agent rpc` MCP support (Stage 2).

Verify with:
- `go test -count=1 -race ./internal/server -run 'TestACPAgent.*MCPServers|TestACPClearPromptClearsTranscript'`
- `go test ./internal/core ./internal/proto ./internal/server ./cmd/ezh`
- `go vet ./internal/core ./internal/proto ./internal/server ./cmd/ezh`
- `gofmt -l internal/core internal/proto internal/server cmd/ezh`

Remove `.plan.md` and commit your changes on this worktree branch when done (never commit or push to `main` or `master`).
