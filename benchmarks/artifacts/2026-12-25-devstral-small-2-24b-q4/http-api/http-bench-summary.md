# HTTP API Benchmark Summary — Devstral Small 2 24B UD-Q4_K_XL (llama.cpp 1.2.0)

- **Date:** `2026-12-25T23:28:31+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Devstral-Small-2-24B-Instruct-2512-GGUF/snapshots/6e458b8add42681bfd023de5eab93637694aaf82/Devstral-Small-2-24B-Instruct-2512-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 2977.75M  free = 1118.25M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 2961.75M  free = 1134.25M  (encrypted)`
- **Server RSS (before / after):** `19465.6 MiB` / `23707.4 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 579 | 128 | 1420.3 ± 104.4 | 409.07 ± 28.88 | 18.33 ± 0.08 | 54.5 ± 0.2 | 395.81 ± 34.75 | 18.33 ± 0.08 | 21 |
| medium_cold_~4k | cold | 3 | 4317 | 128 | 10545.9 ± 111.6 | 409.39 ± 4.31 | 17.70 ± 0.12 | 56.5 ± 0.4 | 407.80 ± 4.31 | 17.70 ± 0.12 | 25 |
| long_cold_~16k | cold | 2 | 17033 | 128 | 49579.8 ± 29.4 | 343.54 ± 0.21 | 15.79 ± 0.04 | 63.3 ± 0.2 | 343.58 ± 0.41 | 15.79 ± 0.04 | 24 |
| prefix_cache_~16k | cold | 1 | 16998 | 128 | 49760.3 | 341.60 | 15.66 | 63.9 | 342.24 | 15.66 | 2 |
| prefix_cache_~16k | warm | 3 | 17000 | 128 | 395.5 ± 0.8 | 42983.92 ± 85.79 | 15.66 | 63.9 ± 0.0 | 71.45 ± 2.75 | 15.66 | 16973 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `49760.3 ms` → `395.5 ms` (**125.82x** быстрее).
