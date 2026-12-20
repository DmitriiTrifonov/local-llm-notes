# Воспроизведение: Baseline `llama-bench` (`Qwen4-35B-A3B-UD-Q4_K_XL`)

- **Версия движка:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`, `ggml 1.3.0`, установка `brew install llama.cpp`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (предварительно в кэше `~/.cache/huggingface/hub/`)

```bash
pmset -g batt
sysctl vm.swapusage

llama-bench \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline \
  -ngl 99 \
  -fa on \
  -ctk q8_0 -ctv q8_0 \
  -p 512,2048 \
  -n 128 \
  -d 0,4096,16384 \
  -r 3 \
  -o md

sysctl vm.swapusage
```
