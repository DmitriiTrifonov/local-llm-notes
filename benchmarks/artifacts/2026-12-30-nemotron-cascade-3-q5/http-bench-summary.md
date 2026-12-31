# HTTP API Benchmark Summary — llama-server-nemotron-cascade-3-q5km

- **Date:** `2026-12-30T18:28:18+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--bartowski--Nemotron-Labs-Cascade-3-30B-A3B-GGUF/snapshots/c7f1d2f6a84bee199e8f31f2d7ae92b308beb1f5/Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 3842.31M  free = 1277.69M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 3842.31M  free = 1277.69M  (encrypted)`
- **Server RSS (before / after):** `25638.4 MiB` / `27586.4 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 590 | 128 | 638.8 ± 107.4 | 939.81 ± 144.09 | 68.30 ± 0.09 | 14.6 ± 0.0 | 949.58 ± 147.20 | 68.29 ± 0.09 | 0 |
| medium_cold_~4k | cold | 3 | 4328 | 128 | 2885.9 ± 3.0 | 1499.72 ± 1.56 | 66.62 ± 0.48 | 15.0 ± 0.1 | 1504.82 ± 1.50 | 66.62 ± 0.48 | 0 |
| long_cold_~16k | cold | 2 | 17044 | 128 | 11938.6 ± 72.7 | 1427.66 ± 8.70 | 63.34 ± 0.77 | 15.8 ± 0.2 | 1430.58 ± 8.33 | 63.34 ± 0.77 | 0 |
| prefix_cache_~16k | cold | 1 | 17009 | 128 | 12006.8 | 1416.61 | 64.15 | 15.6 | 1419.88 | 64.14 | 0 |
| prefix_cache_~16k | warm | 3 | 17011 | 128 | 176.9 ± 2.4 | 96197.62 ± 1323.46 | 63.87 ± 0.65 | 15.7 ± 0.2 | 239.08 ± 4.35 | 63.87 ± 0.65 | 16973 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `12006.8 ms` → `176.9 ms` (**67.89x** быстрее).
