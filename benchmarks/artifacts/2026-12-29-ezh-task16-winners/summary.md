# Сводка матрицы `ezh` RPC/ACP: `ezh-task16-winners`

| Config | Kind | Task | State | Verify | Wall (s) | Turns | In | Out | Cached | Swap Δ (MB) | Branch |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `strata-128k-low-pi-rpc` | `rpc` | `16-general-diff-view` | `idle` | **PASS** | 1098.5 | 1 | 271426 | 54581 | 12224254 | -62.0 | `exp/ezh-task16-winners/strata-128k-low-pi-rpc__16-general-diff-view` |
| `strata-128k-pi-rpc` | `rpc` | `16-general-diff-view` | `idle` | **PASS** | 1811.8 | 1 | 190807 | 105900 | 10740549 | +317.9 | `exp/ezh-task16-winners/strata-128k-pi-rpc__16-general-diff-view` |
| `muse-q4-high-pi-rpc` | `rpc` | `16-general-diff-view` | `timeout` | **ERROR** | 2403.3 | 0 | 194856 | 16422 | 1198358 | -104.1 | `exp/ezh-task16-winners/muse-q4-high-pi-rpc__16-general-diff-view` |
| `qwen4-ud35-low-preserve-pi-rpc` | `rpc` | `16-general-diff-view` | `timeout` | **ERROR** | 2411.7 | 0 | 226877 | 22627 | 2814884 | -80.0 | `exp/ezh-task16-winners/qwen4-ud35-low-preserve-pi-rpc__16-general-diff-view` |

## Ревью веток

```bash
git diff main...exp/ezh-task16-winners/strata-128k-low-pi-rpc__16-general-diff-view   # strata-128k-low-pi-rpc / 16-general-diff-view
git diff main...exp/ezh-task16-winners/strata-128k-pi-rpc__16-general-diff-view   # strata-128k-pi-rpc / 16-general-diff-view
git diff main...exp/ezh-task16-winners/muse-q4-high-pi-rpc__16-general-diff-view   # muse-q4-high-pi-rpc / 16-general-diff-view
git diff main...exp/ezh-task16-winners/qwen4-ud35-low-preserve-pi-rpc__16-general-diff-view   # qwen4-ud35-low-preserve-pi-rpc / 16-general-diff-view
```
