# Воспроизведение: `Eval Suite v1` на `Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M` (`nemotron-cascade-3-budget`)

- **Дата:** 2026-12-31
- **Железо:** MacBook Pro, Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory
- **Движок:** `llama.cpp 1.2.0` (`llama-server`, Metal)
- **Модель:** `$HOME/.cache/huggingface/hub/models--bartowski--Nemotron-Labs-Cascade-3-30B-A3B-GGUF/snapshots/*/Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M.gguf`
- **Пресет:** `nemotron-cascade-3-budget` (`-c 131072 -np 1 -fa on -ctk q8_0 -ctv q8_0 --reasoning-budget 4096 --offline --host 127.0.0.1`)

## Команды

```bash
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1

# 1. Запуск сервера
./configs/llm-ctl.sh start nemotron-cascade-3-budget 8080 131072

# 2. Проверка оффлайн-изоляции и swap
lsof -nP -a -p "$(cat "$HOME/.local/state/local-llm/server-8080.pid")" -i
sysctl -n vm.swapusage

# 3. Прогон Eval Suite v1 (16 задач, max_tokens=3072, temp=0.0)
python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --model Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M \
  --engine-label nemotron-cascade-3-q5-budget \
  --out-dir benchmarks/artifacts/2026-12-31-eval-nemotron-cascade-3-q5-budget

# 4. Остановка сервера и проверка swap
sysctl -n vm.swapusage
./configs/llm-ctl.sh stop 8080
```

## Примечание по `--reasoning-budget 4096`

В `eval-quality-suite.py` дефолт `max_tokens=3072`, что меньше `--reasoning-budget 4096`. Поэтому все 3 провала (`code_expr_eval`, `ifeval_russian_constraints`, `math_combinatorics`) завершились с `finish=length` (`3072` out tok) до срабатывания бюджета рассуждений. Для честной проверки эффекта бюджета стоит повторить с `--reasoning-budget 2048` или `--max-tokens 6144`.
