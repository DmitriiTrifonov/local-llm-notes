# Сводка матрицы `ezh` RPC/ACP: `ezh-task15-shortcuts`

| Config | Kind | Task | State | Verify | Wall (s) | Turns | In | Out | Cached | Swap Δ (MB) | Branch |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen4-pi-rpc` | `rpc` | `15-tile-shortcuts` | `idle` | **PASS** | 401.9 | 1 | 81285 | 12293 | 579997 | +0.0 | `exp/ezh-task15-shortcuts/qwen4-pi-rpc__15-tile-shortcuts` |
| `qwen4-opencode-acp` | `acp` | `15-tile-shortcuts` | `error` | **n/a** | 900.7 | 0 | 0 | 0 | 0 | +1589.2 | `exp/ezh-task15-shortcuts/qwen4-opencode-acp__15-tile-shortcuts` |
| `strata-pi-rpc` | `rpc` | `15-tile-shortcuts` | `idle` | **PASS** | 57.5 | 1 | 25621 | 1265 | 126724 | -8.0 | `exp/ezh-task15-shortcuts/strata-pi-rpc__15-tile-shortcuts` |

## Ревью веток

```bash
git diff main...exp/ezh-task15-shortcuts/qwen4-pi-rpc__15-tile-shortcuts   # qwen4-pi-rpc / 15-tile-shortcuts
git diff main...exp/ezh-task15-shortcuts/qwen4-opencode-acp__15-tile-shortcuts   # qwen4-opencode-acp / 15-tile-shortcuts
git diff main...exp/ezh-task15-shortcuts/strata-pi-rpc__15-tile-shortcuts   # strata-pi-rpc / 15-tile-shortcuts
```
