# HTTP API Benchmark Summary — gpt-oss-20b MXFP4 (llama.cpp 1.2.0)

- **Date:** `2026-12-25T23:09:55+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 3361.75M  free = 734.25M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 3297.75M  free = 798.25M  (encrypted)`
- **Server RSS (before / after):** `12596.4 MiB` / `13181.6 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 514 | 128 | 359.4 ± 7.6 | 1430.42 ± 29.79 | 85.31 ± 2.17 | 11.7 ± 0.3 | 1434.38 ± 14.57 | 83.28 ± 2.04 | 59 |
| medium_cold_~4k | cold | 3 | 3394 | 128 | 1990.2 ± 96.8 | 1707.97 ± 80.77 | 84.17 ± 0.39 | 11.9 ± 0.1 | 1736.01 ± 60.17 | 81.15 ± 1.87 | 57 |
| long_cold_~16k | cold | 2 | 13174 | 128 | 8822.8 ± 202.9 | 1493.57 ± 34.34 | 74.02 ± 0.11 | 13.5 ± 0.0 | 1499.33 ± 33.82 | 72.19 ± 0.12 | 57 |
| prefix_cache_~16k | cold | 1 | 13146 | 128 | 9072.8 | 1448.95 | 73.97 | 13.5 | 1454.54 | 72.19 | 57 |
| prefix_cache_~16k | warm | 3 | 13148 | 128 | 203.9 ± 6.1 | 64532.25 ± 1936.71 | 74.31 ± 0.26 | 13.5 ± 0.1 | 183.05 ± 3.83 | 72.50 ± 0.26 | 13122 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `9072.8 ms` → `203.9 ms` (**44.50x** быстрее).
