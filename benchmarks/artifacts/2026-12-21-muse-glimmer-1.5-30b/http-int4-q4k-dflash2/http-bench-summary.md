# HTTP API Benchmark Summary — llama-server 1.2.0 (INT4-Q4_K + DFlash-2 draft-dflash2 n=15, q8_0 KV, -c 32768)

- **Date:** `2026-12-21T21:32:18+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/916bf4e6737f6e99751310a7d4c569f21da516aa/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`
- **Suite:** `quick` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 3526.62M  free = 1593.38M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 3526.62M  free = 1593.38M  (encrypted)`
- **Server RSS (before / after):** `17440.6 MiB` / `18102.4 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2417.1 ± 4.5 | 244.92 ± 0.45 | 45.97 ± 2.09 | 21.8 ± 1.0 | 267.23 ± 0.45 | 42.91 ± 1.82 | 0 |
| medium_cold_~4k | cold | 2 | 3472 | 128 | 10839.4 ± 12.5 | 320.31 ± 0.37 | 22.80 ± 0.83 | 43.9 ± 1.6 | 326.90 ± 0.35 | 21.99 ± 0.76 | 0 |
