# Воспроизведение: `llama.cpp` 32K, KV-кэш (`f16` / `q8_0` / `q4_0`) и 31K Passkey/NIAH

- **Версия движка:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`, `ggml 1.3.0`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (офлайн из кэша HF)

## 1. `llama-bench` на глубинах `0 / 16384 / 32768`

```bash
for kv in q8_0 q4_0 f16; do
  sysctl vm.swapusage
  llama-bench \
    -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
    --offline -ngl 99 -fa on -ctk "${kv}" -ctv "${kv}" \
    -p 512,2048 -n 128 -d 0,16384,32768 -r 3 -o md
  sysctl vm.swapusage
done
```

## 2. Матрица потребления Metal-памяти (`llama-fit-params`)

```bash
for c in 32768 65536 131072 262144; do
  for kv in f16 q8_0 q4_0; do
    llama-fit-params \
      -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
      --offline -ngl 99 -c "${c}" -fa on -ctk "${kv}" -ctv "${kv}" --verbose
  done
done
```

## 3. Проверка 31K Passkey / NIAH (`llama-completion`)

*`llama-passkey` в 1.2.0 игнорирует `-c 32768` на 1M-моделях (см. `passkey-probe.txt`), поэтому прогон делается через `llama-completion`:*

```bash
# Для каждого kv in f16 q8_0 q4_0 и сгенерированного prompt.txt (~31.1K classic / ~31.3K varied, позиции 10%/50%/90%)
llama-completion \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline -ngl 99 -c 32768 -fa on -ctk "${kv}" -ctv "${kv}" \
  -no-cnv --no-display-prompt --temp 0 -n 24 -f prompt.txt < /dev/null
```
