# HTTP API Benchmark Summary — mlx_lm.server 0.32.3.dev33+g27402086c (PR #2140, mlx 0.33.0, 4bit-text)

- **Date:** `2026-12-20T20:29:28+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `mlx-community/Qwen4-35B-A3B-4bit-text`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 3387.19M  free = 708.81M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 3299.12M  free = 796.88M  (encrypted)`
- **Server RSS (before / after):** `19912.1 MiB` / `30006.3 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 576 | 128 | 599.5 ± 130.9 | 988.84 ± 192.62 | 61.74 ± 0.32 | 16.2 ± 0.1 | — | — | — |
| medium_cold_~4k | cold | 3 | 4124 | 128 | 2617.5 ± 142.0 | 1578.56 ± 83.11 | 56.44 ± 3.38 | 17.8 ± 1.1 | — | — | — |
| long_cold_~16k | cold | 2 | 16188 | 128 | 10381.0 ± 104.5 | 1559.46 ± 15.70 | 54.77 ± 1.90 | 18.3 ± 0.6 | — | — | — |
| prefix_cache_~16k | cold | 1 | 16150 | 128 | 9794.0 | 1648.97 | 56.72 | 17.6 | — | — | — |
| prefix_cache_~16k | warm | 3 | 16152 | 128 | 154.0 ± 6.7 | 104995.14 ± 4680.65 | 57.70 ± 1.88 | 17.4 ± 0.6 | — | — | — |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `9794.0 ms` → `154.0 ms` (**63.58x** быстрее).
