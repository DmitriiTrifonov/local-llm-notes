# HTTP API Benchmark Summary — llama-server 1.2.0 — Inkling-2-Mini-IQ4_NL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T13:39:58+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--ggml-org--Inkling-2-Mini-GGUF/snapshots/0bdc580634ceac4c4d921f452777bf44228de9af/Inkling-2-Mini-IQ4_NL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 2926.88M  free = 1169.12M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 2192.56M  free = 879.44M  (encrypted)`
- **Server RSS (before / after):** `17478.1 MiB` / `20213.0 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 525 | 128 | 2459.4 ± 265.2 | 214.72 ± 23.16 | 19.74 ± 0.49 | 50.7 ± 1.3 | 222.23 ± 22.52 | 19.45 ± 0.47 | 4 |
| medium_cold_~4k | cold | 2 | 3885 | 128 | 37741.3 ± 301.4 | 102.94 ± 0.82 | 13.68 ± 0.70 | 73.2 ± 3.7 | 103.12 ± 0.87 | 13.48 ± 0.71 | 9 |
| long_cold_~16k | cold | 2 | 15295 | 128 | 254629.0 ± 955.3 | 60.07 ± 0.23 | 8.02 | 124.7 ± 0.0 | 60.09 ± 0.23 | 7.91 ± 0.01 | 9 |
| prefix_cache_~16k | cold | 1 | 15266 | 128 | 249156.2 | 61.27 | 7.90 | 126.6 | 61.35 | 7.76 | 0 |
| prefix_cache_~16k | warm | 2 | 15268 | 128 | 1648.8 ± 12.4 | 9260.48 ± 69.48 | 7.99 ± 0.01 | 125.2 ± 0.1 | 21.75 ± 0.03 | 7.85 ± 0.01 | 15239 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `249156.2 ms` → `1648.8 ms` (**151.11x** быстрее).
