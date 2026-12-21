# HTTP API Benchmark Summary — llama-server 1.2.0 (INT4-Q4_K, no draft, q8_0 KV, -c 32768)

- **Date:** `2026-12-21T21:29:53+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/916bf4e6737f6e99751310a7d4c569f21da516aa/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`
- **Suite:** `quick` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 3534.62M  free = 1585.38M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 3534.62M  free = 1585.38M  (encrypted)`
- **Server RSS (before / after):** `15462.9 MiB` / `15830.0 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2395.1 ± 5.1 | 247.16 ± 0.53 | 15.50 ± 0.08 | 64.5 ± 0.3 | 270.11 ± 0.25 | 15.13 ± 0.08 | 0 |
| medium_cold_~4k | cold | 2 | 3472 | 128 | 10725.2 ± 34.0 | 323.73 ± 1.03 | 15.47 ± 0.07 | 64.7 ± 0.3 | 330.20 ± 1.09 | 15.10 ± 0.07 | 0 |
