# HTTP API Benchmark Summary — llama-server 1.2.0 (INT4-Q4_K + DFlash-2 draft-dflash n=15, q8_0 KV, -c 32768)

- **Date:** `2026-12-21T21:31:16+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/916bf4e6737f6e99751310a7d4c569f21da516aa/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`
- **Suite:** `quick` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 5120.00M  used = 3526.62M  free = 1593.38M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 5120.00M  used = 3526.62M  free = 1593.38M  (encrypted)`
- **Server RSS (before / after):** `17414.7 MiB` / `18076.6 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2426.5 ± 3.6 | 243.97 ± 0.36 | 52.44 ± 11.72 | 19.6 ± 4.4 | 266.29 ± 0.49 | 48.38 ± 10.02 | 0 |
| medium_cold_~4k | cold | 2 | 3472 | 128 | 10839.0 ± 27.3 | 320.33 ± 0.81 | 23.59 ± 1.29 | 42.5 ± 2.3 | 328.89 ± 1.61 | 22.45 ± 0.84 | 0 |
