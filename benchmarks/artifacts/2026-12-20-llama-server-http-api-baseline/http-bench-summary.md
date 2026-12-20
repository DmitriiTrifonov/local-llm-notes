# HTTP API Benchmark Summary — llama-server 1.2.0 (q8_0 KV, -c 32768, -np 1, --no-mmproj)

- **Date:** `2026-12-20T19:54:35+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL`
- **Suite:** `standard` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 3072.00M  used = 2003.94M  free = 1068.06M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 3072.00M  used = 1939.94M  free = 1132.06M  (encrypted)`
- **Server RSS (before / after):** `24301.2 MiB` / `27436.6 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 3 | 576 | 128 | 572.6 ± 4.5 | 1006.04 ± 7.96 | 53.44 ± 0.23 | 18.7 ± 0.1 | 992.93 ± 7.85 | 53.45 ± 0.23 | 13 |
| medium_cold_~4k | cold | 3 | 4124 | 128 | 4090.6 ± 7.7 | 1008.16 ± 1.90 | 52.57 ± 0.24 | 19.0 ± 0.1 | 1006.94 ± 1.93 | 52.56 ± 0.24 | 13 |
| long_cold_~16k | cold | 2 | 16188 | 128 | 16852.2 ± 266.2 | 960.71 ± 15.17 | 52.38 ± 1.70 | 19.1 ± 0.6 | 960.80 ± 15.56 | 52.38 ± 1.70 | 13 |
| prefix_cache_~16k | cold | 1 | 16150 | 128 | 16477.1 | 980.15 | 53.18 | 18.8 | 980.55 | 53.18 | 13 |
| prefix_cache_~16k | warm | 3 | 16152 | 128 | 173.1 ± 17.5 | 93905.84 ± 9124.14 | 52.47 ± 0.37 | 19.1 ± 0.1 | 212.36 ± 28.51 | 52.46 ± 0.37 | 16116 |

**Prefix Cache Speedup (`prefix_cache_~16k`):** TTFT `16477.1 ms` → `173.1 ms` (**95.17x** быстрее).
