# HTTP API Benchmark Summary — llama-server 1.2.0 (UD3.5 UD-Q4_K_XL, q8_0 KV, -c 32768, -np 1, --no-mmproj)

- **Date:** `2026-12-29T09:11:50+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/b068eeccbecff93347583944ec4d42bca763b8ce/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 4439.81M  free = 680.19M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 4415.81M  free = 704.19M  (encrypted)`
- **Server RSS (before / after):** `24460.2 MiB` / `27602.5 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 576 | 128 | 621.7 ± 21.2 | 927.23 ± 31.69 | 47.81 ± 1.36 | 20.9 ± 0.6 | 916.15 ± 33.09 | 47.80 ± 1.36 | 13 |
| medium_cold_~4k | cold | 3 | 4124 | 128 | 4395.0 ± 186.1 | 939.46 ± 39.78 | 47.41 ± 1.81 | 21.1 ± 0.8 | 938.86 ± 39.15 | 47.41 ± 1.81 | 13 |
| long_cold_~16k | cold | 2 | 16188 | 128 | 18819.7 ± 289.6 | 860.26 ± 13.23 | 45.56 ± 0.74 | 21.9 ± 0.3 | 860.40 ± 13.56 | 45.56 ± 0.74 | 13 |
| prefix_cache_~16k | cold | 1 | 16150 | 128 | 18846.1 | 856.94 | 43.90 | 22.8 | 857.25 | 43.90 | 13 |
| prefix_cache_~16k | warm | 3 | 16152 | 128 | 193.5 ± 21.0 | 84097.10 ± 8834.21 | 46.93 ± 1.82 | 21.3 ± 0.8 | 190.08 ± 26.55 | 46.93 ± 1.82 | 16116 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `18846.1 ms` → `193.5 ms` (**97.38x** быстрее).
