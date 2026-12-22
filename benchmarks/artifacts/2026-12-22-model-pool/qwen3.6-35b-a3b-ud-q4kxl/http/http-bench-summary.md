# HTTP API Benchmark Summary — llama-server 1.2.0 — Qwen3.6-35B-A3B-UD-Q4_K_XL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T16:15:27+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Qwen3.6-35B-A3B-GGUF/snapshots/a483e9e6cbd595906af30beda3187c2663a1118c/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1960.56M  free = 1111.44M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1960.56M  free = 1111.44M  (encrypted)`
- **Server RSS (before / after):** `21669.2 MiB` / `23861.5 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 563 | 128 | 445.6 ± 21.8 | 1265.11 ± 61.92 | 64.66 ± 0.23 | 15.5 ± 0.1 | 1282.36 ± 62.47 | 64.66 ± 0.23 | 0 |
| medium_cold_~4k | cold | 2 | 4111 | 128 | 2714.1 ± 11.5 | 1514.70 ± 6.40 | 59.61 ± 3.23 | 16.8 ± 0.9 | 1519.22 ± 7.80 | 59.61 ± 3.23 | 0 |
| long_cold_~16k | cold | 2 | 16175 | 128 | 12079.6 ± 112.3 | 1339.10 ± 12.45 | 52.30 ± 0.38 | 19.1 ± 0.1 | 1341.05 ± 11.76 | 52.30 ± 0.37 | 0 |
| prefix_cache_~16k | cold | 1 | 16137 | 128 | 12356.4 | 1305.97 | 52.34 | 19.1 | 1308.37 | 52.34 | 0 |
| prefix_cache_~16k | warm | 2 | 16140 | 128 | 162.7 ± 2.7 | 99215.32 ± 1647.08 | 51.72 ± 0.21 | 19.3 ± 0.1 | 239.84 ± 8.89 | 51.72 ± 0.20 | 16102 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `12356.4 ms` → `162.7 ms` (**75.95x** быстрее).
