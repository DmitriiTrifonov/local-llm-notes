# HTTP API Benchmark Summary — Strata Metal (commit 1503ce9, q4_lite, UD-Q4_K_XL, --mmap-experts --expert-cache 64 --kv int8 --ple-io direct)

- **Date:** `2026-12-20T21:03:29+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `qwen4-35b-a3b-ud-q4_k_xl`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 4249.12M  free = 870.88M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 4129.12M  free = 990.88M  (encrypted)`
- **Server RSS (before / after):** `175.6 MiB` / `171.0 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 576 | 128 | 457.5 ± 50.2 | 1268.61 ± 130.98 | 60.44 ± 0.51 | 16.6 ± 0.1 | 1326.20 ± 143.00 | 60.40 ± 0.52 | 0 |
| medium_cold_~4k | cold | 3 | 4124 | 128 | 2334.3 ± 113.1 | 1769.37 ± 83.42 | 64.47 ± 1.03 | 15.5 ± 0.2 | 1784.80 ± 85.40 | 64.43 ± 1.01 | 0 |
| long_cold_~16k | cold | 2 | 16188 | 128 | 8726.7 ± 118.6 | 1855.17 ± 25.22 | 68.03 ± 4.33 | 14.7 ± 0.9 | 1860.15 ± 25.10 | 67.95 ± 4.31 | 0 |
| prefix_cache_~16k | cold | 1 | 16150 | 128 | 8831.3 | 1828.73 | 64.06 | 15.6 | 1833.80 | 64.00 | 0 |
| prefix_cache_~16k | warm | 3 | 16152 | 128 | 261.7 ± 18.6 | 61913.29 ± 4338.53 | 67.42 ± 4.93 | 14.9 ± 1.1 | 147.90 ± 5.06 | 67.37 ± 4.90 | 16116 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `8831.3 ms` → `261.7 ms` (**33.74x** быстрее).
