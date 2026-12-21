# HTTP API Benchmark Summary — llama-server 1.2.0 (UD-Q6_K_XL + DFlash-2 n=15, q8_0 KV, -c 32768)

- **Date:** `2026-12-21T21:53:23+03:00`
- **Endpoint:** `http://127.0.0.1:8080`
- **Model:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/3fd47b689ebdc2e160b537717cae869a85e1811a/Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf`
- **Suite:** `quick` (`max_tokens=128`, `temp=0.0`, `disable_thinking=False`)
- **Swap before:** `vm.swapusage: total = 4096.00M  used = 2949.38M  free = 1146.62M  (encrypted)`
- **Swap after:** `vm.swapusage: total = 4096.00M  used = 2949.38M  free = 1146.62M  (encrypted)`
- **Server RSS (before / after):** `27236.2 MiB` / `27898.1 MiB`

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| short_cold_~512t | cold | 2 | 592 | 128 | 2612.1 ± 40.7 | 226.67 ± 3.54 | 41.69 ± 7.20 | 24.4 ± 4.2 | 248.68 ± 4.31 | 38.77 ± 6.24 | 0 |
| medium_cold_~4k | cold | 2 | 3472 | 128 | 10981.4 ± 53.5 | 316.17 ± 1.54 | 23.27 ± 0.01 | 43.0 ± 0.0 | 323.62 ± 1.31 | 22.29 ± 0.04 | 0 |
