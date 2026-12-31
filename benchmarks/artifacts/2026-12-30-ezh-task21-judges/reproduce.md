# Reproduce: слепое судейство `21-acp-permission-allow-always`

- **Дата:** 2026-12-30
- **Базовый коммит (`$HOME/Developer/ezh`):** `35f8c41`
- **Сравнённые ветки (ключи раскрыты только после завершения всех судей):**
  - `A`: `5c29e7a` (`strata-128k`)
  - `B`: `f0b84c0` (`muse-q4-high`)
  - `C`: `db12574` (`strata-128k-low`)
  - `D`: `9c42ee4` (`qwen4-ud35-128k-budget`)

```bash
OUT="$HOME/Developer/llm/benchmarks/artifacts/2026-12-30-ezh-task21-judges"
mkdir -p "$OUT"
git -C "$HOME/Developer/ezh" show 35f8c41:docs/tasks/21-acp-permission-allow-always.md > "$OUT/task-spec.md"
git -C "$HOME/Developer/ezh" diff 35f8c41..5c29e7a > "$OUT/diff-A.patch"
git -C "$HOME/Developer/ezh" diff 35f8c41..f0b84c0 > "$OUT/diff-B.patch"
git -C "$HOME/Developer/ezh" diff 35f8c41..db12574 > "$OUT/diff-C.patch"
git -C "$HOME/Developer/ezh" diff 35f8c41..9c42ee4 > "$OUT/diff-D.patch"
```
