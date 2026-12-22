# HTTP API Benchmark Summary — llama-server 1.2.0 — gemma-4-26B-A4B-it-UD-Q4_K_XL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T12:19:54+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/c099eb48e663fd284577b04978a94ffccb261841/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1483.06M  free = 1588.94M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1483.06M  free = 1588.94M  (encrypted)`
- **Server RSS (before / after):** `16939.2 MiB` / `19488.8 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 762.0 ± 236.8 | 816.33 ± 253.73 | 53.92 ± 0.20 | 18.6 ± 0.1 | 915.57 ± 319.92 | 52.41 ± 0.23 | 0 |
| medium_cold_~4k | cold | 2 | 4332 | 128 | 3384.4 ± 381.7 | 1288.20 ± 145.29 | 49.19 ± 0.06 | 20.3 ± 0.0 | 1317.01 ± 153.78 | 48.05 ± 0.07 | 0 |
| long_cold_~16k | cold | 2 | 17048 | 128 | 14273.2 ± 369.4 | 1194.81 ± 30.93 | 42.26 ± 0.20 | 23.7 ± 0.1 | 1219.47 ± 8.41 | 38.89 ± 3.13 | 0 |
| prefix_cache_~16k | cold | 1 | 17007 | 128 | 13864.6 | 1226.65 | 42.12 | 23.7 | 1235.13 | 41.15 | 0 |
| prefix_cache_~16k | warm | 2 | 17010 | 128 | 255.8 ± 3.5 | 66513.26 ± 901.81 | 42.16 ± 0.09 | 23.7 ± 0.1 | 169.45 ± 4.99 | 41.19 ± 0.08 | 16980 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `13864.6 ms` → `255.8 ms` (**54.21x** быстрее).
