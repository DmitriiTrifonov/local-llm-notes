# HTTP API Benchmark Summary — gpt-oss-20b MXFP4 + EAGLE-3 (llama.cpp 1.2.0)

- **Date:** `2026-12-25T23:16:53+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 3161.75M  free = 934.25M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 3153.75M  free = 942.25M  (encrypted)`
- **Server RSS (before / after):** `12683.1 MiB` / `13265.8 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 514 | 128 | 369.4 ± 10.8 | 1392.35 ± 41.49 | 85.76 ± 1.64 | 11.7 ± 0.2 | 1396.72 ± 33.60 | 83.52 ± 1.64 | 59 |
| medium_cold_~4k | cold | 3 | 3394 | 128 | 2202.8 ± 26.6 | 1540.88 ± 18.51 | 83.60 ± 2.80 | 12.0 ± 0.4 | 1552.65 ± 19.83 | 80.18 ± 1.04 | 57 |
| long_cold_~16k | cold | 2 | 13174 | 128 | 9792.9 ± 294.0 | 1345.87 ± 40.40 | 73.38 ± 0.89 | 13.6 ± 0.2 | 1350.26 ± 40.11 | 71.45 ± 0.83 | 57 |
| prefix_cache_~16k | cold | 1 | 13146 | 128 | 9830.1 | 1337.32 | 75.70 | 13.2 | 1342.12 | 72.51 | 57 |
| prefix_cache_~16k | warm | 3 | 13148 | 128 | 204.3 ± 4.5 | 64357.83 ± 1408.82 | 75.38 ± 2.60 | 13.3 ± 0.5 | 183.16 ± 4.37 | 72.32 ± 0.53 | 13122 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `9830.1 ms` → `204.3 ms` (**48.10x** быстрее).
