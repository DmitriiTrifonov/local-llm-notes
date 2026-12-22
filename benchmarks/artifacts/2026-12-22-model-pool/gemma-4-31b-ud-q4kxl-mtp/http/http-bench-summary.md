# HTTP API Benchmark Summary — llama-server 1.2.0 — gemma-4-31B-it-UD-Q4_K_XL + MTP (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T13:11:26+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-31B-it-GGUF/snapshots/c1ac76e99d5513b141e8adde7288b85c3f9c32ec/gemma-4-31B-it-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1467.06M  free = 1604.94M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1467.06M  free = 1604.94M  (encrypted)`
- **Server RSS (before / after):** `20801.9 MiB` / `30184.0 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2558.6 ± 30.7 | 231.40 ± 2.78 | 29.29 ± 0.81 | 34.2 ± 0.9 | 245.42 ± 1.83 | 28.40 ± 0.75 | 0 |
| medium_cold_~4k | cold | 2 | 4332 | 128 | 15260.7 ± 100.8 | 283.88 ± 1.87 | 27.28 ± 0.04 | 36.7 ± 0.1 | 287.13 ± 1.77 | 26.46 ± 0.02 | 0 |
| long_cold_~16k | cold | 2 | 17048 | 128 | 65378.4 ± 53.6 | 260.76 ± 0.21 | 17.15 ± 1.00 | 58.4 ± 3.4 | 261.87 ± 0.01 | 16.65 ± 1.02 | 0 |
| prefix_cache_~16k | cold | 1 | 17007 | 128 | 66096.7 | 257.30 | 16.46 | 60.7 | 258.40 | 16.04 | 0 |
| prefix_cache_~16k | warm | 2 | 17010 | 128 | 863.2 ± 2.0 | 19706.21 ± 43.73 | 18.34 ± 2.04 | 54.9 ± 6.1 | 45.96 ± 2.05 | 17.82 ± 1.92 | 16980 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `66096.7 ms` → `863.2 ms` (**76.57x** быстрее).
