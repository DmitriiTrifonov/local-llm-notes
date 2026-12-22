# HTTP API Benchmark Summary — llama-server 1.2.0 — gemma-4-26B-A4B-it-UD-Q4_K_XL + MTP (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T16:51:49+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/c099eb48e663fd284577b04978a94ffccb261841/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1896.56M  free = 1175.44M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1896.56M  free = 1175.44M  (encrypted)`
- **Server RSS (before / after):** `17278.7 MiB` / `19836.2 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 527.0 ± 2.9 | 1123.28 ± 6.18 | 95.38 ± 7.97 | 10.5 ± 0.9 | 1231.50 ± 2.06 | 92.45 ± 7.47 | 0 |
| medium_cold_~4k | cold | 2 | 4332 | 128 | 2750.2 ± 2.6 | 1575.18 ± 1.47 | 79.94 ± 5.17 | 12.5 ± 0.8 | 1608.36 ± 0.08 | 77.68 ± 4.94 | 0 |
| long_cold_~16k | cold | 2 | 17048 | 128 | 12350.4 ± 37.3 | 1380.37 ± 4.17 | 55.00 ± 0.95 | 18.2 ± 0.3 | 1389.38 ± 3.42 | 53.62 ± 0.88 | 0 |
| prefix_cache_~16k | cold | 1 | 17007 | 128 | 12510.4 | 1359.43 | 64.17 | 15.6 | 1368.64 | 62.27 | 0 |
| prefix_cache_~16k | warm | 2 | 17010 | 128 | 270.9 ± 36.9 | 63388.84 ± 8628.36 | 59.86 ± 1.55 | 16.7 ± 0.4 | 170.84 ± 5.11 | 57.43 ± 0.38 | 16980 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `12510.4 ms` → `270.9 ms` (**46.19x** быстрее).
