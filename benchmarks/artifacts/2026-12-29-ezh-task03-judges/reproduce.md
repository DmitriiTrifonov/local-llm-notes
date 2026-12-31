# Reproduce: слепое судейство `03-structure-breadcrumbs`

- **Дата:** 2026-12-29
- **Базовый коммит (`$HOME/Developer/ezh`):** `6502233`
- **Сравнённые `PASS`-ветки (ключи раскрыты только после завершения всех судей):**
  - `A`: `15af916` (`exp/ezh-task03-qwen4-budget/qwen4-ud35-128k-budget-pi-rpc__03-structure-breadcrumbs`)
  - `B`: `4df6c80` (`exp/ezh-task03-winners/strata-128k-low-pi-rpc__03-structure-breadcrumbs`)
  - `C`: `302c018` (`exp/ezh-task03-winners/strata-128k-pi-rpc__03-structure-breadcrumbs`)

## Экспорт анонимных патчей

```bash
OUT="$HOME/Developer/llm/benchmarks/artifacts/2026-12-29-ezh-task03-judges"
mkdir -p "$OUT"
git -C "$HOME/Developer/ezh" show 6502233:docs/tasks/03-structure-breadcrumbs.md > "$OUT/task-spec.md"
git -C "$HOME/Developer/ezh" diff 6502233..15af916 > "$OUT/diff-A.patch"
git -C "$HOME/Developer/ezh" diff 6502233..4df6c80 > "$OUT/diff-B.patch"
git -C "$HOME/Developer/ezh" diff 6502233..302c018 > "$OUT/diff-C.patch"
grep -inE "strata|qwen|muse|llama|dflash|bench-ezh|exp/ezh|ud35|128k-low" "$OUT"/diff-*.patch || echo "CLEAN: 0 leaks"
```
