# HTTP API Benchmark Summary — llama-server 1.2.0 (UD-Q4_K_XL + DFlash-2 n=15, q8_0 KV, -c 32768)

- **Date:** `2026-12-21T21:52:32+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/3fd47b689ebdc2e160b537717cae869a85e1811a/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf`
- **Suite:** `quick` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 2957.38M  free = 1138.62M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 2957.38M  free = 1138.62M  (encrypted)`
- **Server RSS (before / after):** `17246.8 MiB` / `17908.3 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2532.1 ± 30.3 | 233.81 ± 2.81 | 44.86 ± 0.71 | 22.3 ± 0.3 | 254.38 ± 3.64 | 41.89 ± 0.59 | 0 |
| medium_cold_~4k | cold | 2 | 3472 | 128 | 11108.7 ± 223.0 | 312.61 ± 6.28 | 25.46 ± 2.00 | 39.4 ± 3.1 | 318.93 ± 6.50 | 24.45 ± 1.86 | 0 |
