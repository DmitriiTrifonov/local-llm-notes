# HTTP API Benchmark Summary — Strata 0.1.85-metal — Qwen3.8-Flash-Next Gyro-S (STRATA_METAL_STREAM=1, no-spec, int8 KV, -c 32768)

- **Date:** `2026-12-22T17:14:42+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `qwen3.8-flash-next-gyro-s`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1888.56M  free = 1183.44M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1888.56M  free = 1183.44M  (encrypted)`
- **Server RSS (before / after):** `144.8 MiB` / `150.6 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 601 | 128 | 1010.8 ± 20.2 | 594.73 ± 11.89 | 31.41 ± 1.66 | 31.9 ± 1.7 | 616.95 ± 12.66 | 31.40 ± 1.70 | 0 |
| medium_cold_~4k | cold | 2 | 4149 | 128 | 5846.7 ± 1.6 | 709.64 ± 0.20 | 33.06 ± 0.45 | 30.3 ± 0.4 | 714.05 ± 0.21 | 33.05 ± 0.49 | 0 |
| long_cold_~16k | cold | 2 | 16213 | 128 | 22770.4 ± 84.5 | 712.03 ± 2.64 | 33.37 ± 0.13 | 30.0 ± 0.1 | 713.25 ± 2.62 | 33.30 ± 0.14 | 0 |
| prefix_cache_~16k | cold | 1 | 16175 | 128 | 22878.9 | 706.98 | 32.67 | 30.6 | 708.20 | 32.60 | 0 |
| prefix_cache_~16k | warm | 2 | 16178 | 128 | 612.1 ± 29.6 | 26461.42 ± 1280.27 | 35.45 ± 0.23 | 28.2 ± 0.2 | 65.30 ± 2.12 | 35.40 ± 0.28 | 16140 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `22878.9 ms` → `612.1 ms` (**37.38x** быстрее).
