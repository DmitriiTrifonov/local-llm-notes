# HTTP API Benchmark Summary — llama-server-thinkingless-q4km

- **Date:** `2026-12-27T21:06:46+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--Ash-Eriga--Qwen4-35B-A3B-Thinkingless-GGUF/snapshots/4f624b20e33a5614135aa64fd6030f79f668e944/Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 1642.31M  free = 1429.69M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1642.31M  free = 1429.69M  (encrypted)`
- **Server RSS (before / after):** `21554.9 MiB` / `24721.1 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 576 | 128 | 560.9 ± 11.4 | 1027.15 ± 21.15 | 64.83 ± 0.25 | 15.4 ± 0.1 | 1014.54 ± 21.65 | 64.83 ± 0.25 | 13 |
| medium_cold_~4k | cold | 3 | 4124 | 128 | 4117.4 ± 86.3 | 1001.91 ± 21.27 | 62.42 ± 3.35 | 16.1 ± 0.8 | 1001.91 ± 23.34 | 62.42 ± 3.34 | 13 |
| long_cold_~16k | cold | 2 | 16188 | 128 | 16332.1 ± 633.6 | 991.92 ± 38.48 | 62.61 ± 1.37 | 16.0 ± 0.3 | 992.22 ± 38.08 | 62.61 ± 1.37 | 13 |
| prefix_cache_~16k | cold | 1 | 16150 | 128 | 16013.9 | 1008.50 | 61.61 | 16.2 | 1009.29 | 61.61 | 13 |
| prefix_cache_~16k | warm | 3 | 16152 | 128 | 167.6 ± 9.5 | 96577.29 ± 5322.33 | 62.01 ± 0.47 | 16.1 ± 0.1 | 218.42 ± 20.89 | 62.00 ± 0.47 | 16116 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `16013.9 ms` → `167.6 ms` (**95.55x** быстрее).
