# Сводка матрицы `ezh` RPC/ACP: `ezh-plan-shared-mcp`

| Config | Kind | Task | State | Verify | Wall (s) | Turns | In | Out | Cached | Swap Δ (MB) | Branch |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `strata-128k-low-pi-rpc` | `rpc` | `plan-shared-mcp` | `idle` | **n/a** | 227.7 | 1 | 76695 | 13027 | 887723 | +1156.8 | `exp/ezh-plan-shared-mcp/strata-128k-low-pi-rpc__plan-shared-mcp` |
| `strata-128k-pi-rpc` | `rpc` | `plan-shared-mcp` | `idle` | **n/a** | 229.4 | 1 | 50414 | 14920 | 741637 | -8.0 | `exp/ezh-plan-shared-mcp/strata-128k-pi-rpc__plan-shared-mcp` |
| `qwen4-ud35-128k-budget-pi-rpc` | `rpc` | `plan-shared-mcp` | `idle` | **n/a** | 868.6 | 1 | 132076 | 29052 | 2094669 | -16.0 | `exp/ezh-plan-shared-mcp/qwen4-ud35-128k-budget-pi-rpc__plan-shared-mcp` |
| `muse-q4-high-pi-rpc` | `rpc` | `plan-shared-mcp` | `timeout` | **ERROR** | 1800.5 | 0 | 93684 | 4565 | 273457 | -40.0 | `exp/ezh-plan-shared-mcp/muse-q4-high-pi-rpc__plan-shared-mcp` |

## Ревью веток

```bash
git diff main...exp/ezh-plan-shared-mcp/strata-128k-low-pi-rpc__plan-shared-mcp   # strata-128k-low-pi-rpc / plan-shared-mcp
git diff main...exp/ezh-plan-shared-mcp/strata-128k-pi-rpc__plan-shared-mcp   # strata-128k-pi-rpc / plan-shared-mcp
git diff main...exp/ezh-plan-shared-mcp/qwen4-ud35-128k-budget-pi-rpc__plan-shared-mcp   # qwen4-ud35-128k-budget-pi-rpc / plan-shared-mcp
git diff main...exp/ezh-plan-shared-mcp/muse-q4-high-pi-rpc__plan-shared-mcp   # muse-q4-high-pi-rpc / plan-shared-mcp
```
