Read `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` and `AGENTS.md` in this worktree.

First write a concise checklist (5-15 lines: files to edit, exact change, tests) to `.plan.md` in the worktree root (do not commit `.plan.md`) and update it as you go.

This branch already includes the full Stage 1 implementation of task 24 (`shared MCP`):
- `6365444` (`S1.1a/S1.1b`: `internal/config/mcp.go`, `mcp_test.go`, `config.go`)
- `6228fef` (`S1.2`: `internal/server/mcp.go`, `mcp_test.go`, `session.go`, `acp.go`, `cmd/ezh/main.go`)
- `87d342d` (`S1.3`: `--mcp-profile` plumbing in `proto`, `core`, `server`, `cmd/ezh/agent.go`)
- `883dd91` (`S1.4`: `ezh mcp config --server <name> --profile <p>` with `Expand: false` + `ezh doctor` `[mcp]` checks)

Implement **Subtask S1.5** (docs & tracker sync) inside this worktree — **no Go code changes**:
- Copy `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` to `docs/tasks/24-shared-mcp.md`, update its status to `done`, check off completed Stage 1 acceptance criteria, and add a concise Progress Log listing commits `6365444`, `6228fef`, `87d342d`, `883dd91` (noting Stage 2 proxy remains optional/deferred).
- Update `docs/tasks/README.md`: add task `24` row under `3. Agents, MCP & Core API` and update the summary counts (`Total tasks`, `Done`, `Medium priority`).
- Update `docs/ARCHITECTURE.md` (in Russian, matching existing style): add a concise "Shared MCP servers" subsection in §4.1 and a `[mcp]` example + rules note in §11.
- Update `docs/agents.md` (edit in place — `docs/AGENTS.md` shares the same inode on this case-insensitive filesystem): add a concise `## Shared MCP` section covering `[mcp]`, profiles/tags, `Expand: false` raw snippets, `EZH_MCP_PROFILE`/`EZH_MCP_OFFLINE`, and keep `## SpannerCG` with a brief migration note pointing to `[mcp.servers.spannercg]`.
- Update root `AGENTS.md` (briefly update the SpannerCG bullet to mention the unified `[mcp]` subsystem and `docs/agents.md`).

Verify with:
- `make check`
- `make size-check`
- `gofmt -l .`

Remove `.plan.md` and commit your changes on this worktree branch when done (never commit or push to `main` or `master`).
