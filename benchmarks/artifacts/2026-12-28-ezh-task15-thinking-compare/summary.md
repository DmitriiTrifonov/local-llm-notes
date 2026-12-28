# Сводка матрицы `ezh` RPC/ACP: `ezh-task15-thinking-compare`

| Config | Kind | Task | State | Verify | Wall (s) | Turns | In | Out | Cached | Swap Δ (MB) | Branch |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `qwen4-low-pi-rpc` | `rpc` | `15-tile-shortcuts` | `error` | **ERROR** | 1040.0 | 0 | 0 | 0 | 0 | -886.9 | `exp/ezh-task15-thinking-compare/qwen4-low-pi-rpc__15-tile-shortcuts` |
| `qwen4-nothink-pi-rpc` | `rpc` | `15-tile-shortcuts` | `error` | **ERROR** | 889.2 | 0 | 0 | 0 | 0 | -80.0 | `exp/ezh-task15-thinking-compare/qwen4-nothink-pi-rpc__15-tile-shortcuts` |
| `qwen4-thinkingless-pi-rpc` | `rpc` | `15-tile-shortcuts` | `timeout` | **ERROR** | 1811.1 | 0 | 286331 | 59014 | 3550457 | -160.0 | `exp/ezh-task15-thinking-compare/qwen4-thinkingless-pi-rpc__15-tile-shortcuts` |

## Ревью веток

```bash
git diff main...exp/ezh-task15-thinking-compare/qwen4-low-pi-rpc__15-tile-shortcuts   # qwen4-low-pi-rpc / 15-tile-shortcuts
git diff main...exp/ezh-task15-thinking-compare/qwen4-nothink-pi-rpc__15-tile-shortcuts   # qwen4-nothink-pi-rpc / 15-tile-shortcuts
git diff main...exp/ezh-task15-thinking-compare/qwen4-thinkingless-pi-rpc__15-tile-shortcuts   # qwen4-thinkingless-pi-rpc / 15-tile-shortcuts
```
