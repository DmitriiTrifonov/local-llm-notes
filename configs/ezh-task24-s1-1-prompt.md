Read `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` and `AGENTS.md` in this worktree.

First write a concise checklist (5-15 lines: files to edit, exact change, tests) to `.plan.md` in the worktree root (do not commit `.plan.md`) and update it as you go.

Implement **Subtasks S1.1a and S1.1b** (the pure `internal/config` layer for `shared MCP`) inside this worktree, following existing repo conventions:
- New `internal/config/mcp.go`: `MCP`, `MCPProfile`, `MCPServer`, `ResolveSel`, `ResolvedServer`, `validateMCP(path, key, section, isProject)`, and `ResolveMCP(global, project MCP, legacy SpannerCG, sel ResolveSel) ([]ResolvedServer, error)`.
- Wire `Config.MCP` and `Project.MCP` (`toml:"mcp"`) and `validateMCP` calls in `internal/config/config.go` beside `validateSpannerCG`. Do NOT modify `SpannerCG`, `ResolveSpannerCG`, or `validateSpannerCG`.
- Enforce all rules from the spec: `legacy [spannercg] -> global -> project` merge, default-disabled, project `.ezh.toml` rejecting secret-shaped literal env values (`token|secret|password|api[_-]?key|passwd` without `$`/`${`) and rejecting `allow_offline = true` relaxation when global defines the server or `sel.Offline` is enforced, profile/tag filtering (`"*"` and untagged excluded under active profile), `Expand=true` (in-memory `$VAR`/`${VAR}` + `{workspace}` expansion) vs `Expand=false` (raw refs preserved), unknown `{token}` & missing `$VAR` fail-fast errors, deterministic name-sorted output, and copy isolation.
- New `internal/config/mcp_test.go` covering all of the above (including `DisallowUnknownFields` typo checks).

**Out of scope for this PR:** `internal/server`, `internal/proto`, `internal/core`, `cmd/ezh`, and docs updates (those are S1.2–S1.5).

Verify with:
- `go test ./internal/config`
- `make test-pure` (or `CGO_ENABLED=0 go test -tags notreesitter ./internal/config`)
- `go vet ./internal/config`
- `gofmt -l internal/config`

Remove `.plan.md` and commit your changes on this worktree branch when done (never commit or push to `main` or `master`).
