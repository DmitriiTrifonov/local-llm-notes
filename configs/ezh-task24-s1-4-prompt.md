Read `/Users/comanche_ak/Developer/llm/benchmarks/artifacts/2027-01-01-ezh-plan-shared-mcp-r2/24-shared-mcp.md` and `AGENTS.md` in this worktree.

First write a concise checklist (5-15 lines: files to edit, exact change, tests) to `.plan.md` in the worktree root (do not commit `.plan.md`) and update it as you go.

This branch already includes **S1.1a/S1.1b (`6365444`), S1.2 (`6228fef`), and S1.3 (`87d342d`)**. Implement **Subtask S1.4** (unified `ezh mcp config` rendering + `ezh doctor` checks) inside this worktree:

- `cmd/ezh/main.go` (`mcpConfigCmd` and `doctorCmd`):
  - Keep `--server ezh` (default) output **byte-for-byte identical** to task 23.
  - Keep `--server spannercg` working without a session and even when disabled (using legacy defaults when undeclared).
  - `--server all` includes `ezh` (when a session resolves) plus every effectively-enabled shared server, sorted deterministically.
  - Support `--server <name>` for any declared server (prints even when disabled, like `spannercg`). Unknown server name → usage + exit 2.
  - Support `--profile <name>` filter calling `config.ResolveMCP` with **`Expand: false`** so printed snippets keep **raw** `$VAR`/`${VAR}` references and literal `{workspace}` (never leak expanded secrets!). Resolve errors → non-zero exit.
  - In `doctorCmd`, add a `[mcp]` resolve check and print a deprecation notice when both legacy `[spannercg]` and `[mcp.servers.spannercg]` coexist (snippet-only migration guidance; never edit user config files).
- Extend `cmd/ezh/main_test.go`:
  - Existing `TestMCPConfigSpannerCGAndAll` stays byte-exact and green.
  - New tests: multi-server `--server all` (sorted), `--server <name>` (incl. disabled), unknown server name (exit 2), `--profile` filter, unexpanded `$VAR` and literal `{workspace}` in output, and `doctor` warning when both `[spannercg]` and `[mcp.servers.spannercg]` exist.

**Out of scope for this PR:** docs updates (`S1.5`), editing any agent config file, and Stage 2 proxy commands.

Verify with:
- `go test -count=1 ./cmd/ezh`
- `go vet ./cmd/ezh`
- `gofmt -l cmd/ezh`

Remove `.plan.md` and commit your changes on this worktree branch when done (never commit or push to `main` or `master`).
