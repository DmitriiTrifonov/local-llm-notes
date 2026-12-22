# HTTP API Benchmark Summary — llama-server 1.2.0 — gemma-4-31B-it-UD-Q4_K_XL (q8_0 KV, -c 32768)

- **Date:** `2026-12-22T12:42:11+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--gemma-4-31B-it-GGUF/snapshots/c1ac76e99d5513b141e8adde7288b85c3f9c32ec/gemma-4-31B-it-UD-Q4_K_XL.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1467.06M  free = 1604.94M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1467.06M  free = 1604.94M  (encrypted)`
- **Server RSS (before / after):** `19991.0 MiB` / `29367.3 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2854.2 ± 0.2 | 207.42 ± 0.02 | 11.88 ± 0.18 | 84.2 ± 1.2 | 230.45 ± 4.03 | 11.59 ± 0.13 | 0 |
| medium_cold_~4k | cold | 2 | 4332 | 128 | 16445.7 ± 71.7 | 263.42 ± 1.15 | 11.48 ± 0.02 | 87.1 ± 0.1 | 268.52 ± 0.43 | 11.20 ± 0.01 | 0 |
| long_cold_~16k | cold | 2 | 17048 | 128 | 71064.3 ± 736.2 | 239.91 ± 2.49 | 9.96 ± 0.08 | 100.4 ± 0.9 | 241.21 ± 2.32 | 9.71 ± 0.06 | 0 |
| prefix_cache_~16k | cold | 1 | 17007 | 128 | 71218.8 | 238.80 | 9.76 | 102.4 | 240.30 | 9.50 | 0 |
| prefix_cache_~16k | warm | 2 | 17010 | 128 | 977.6 ± 30.4 | 17407.97 ± 543.18 | 9.91 ± 0.21 | 100.9 ± 2.1 | 45.55 ± 2.27 | 9.68 ± 0.18 | 16980 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `71218.8 ms` → `977.6 ms` (**72.85x** быстрее).
