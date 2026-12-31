# Reproduce: слепое судейство `20-toolstrip-hints-and-tooltips`

- **Дата:** 2026-12-30
- **Базовый коммит (`$HOME/Developer/ezh`):** `69382aa`
- **Сравнённые ветки (ключи раскрыты только после завершения всех судей):**
  - `A`: `362ad18` (`muse-q4-high`)
  - `B`: `733bd14` (`strata-128k`)
  - `C`: `98203fb` (`occ-4b-128k`)
  - `D`: `8bbce63` (`qwen4-ud35-128k-budget`)
  - `E`: `ba3e897` (`strata-128k-low`)

```bash
OUT="$HOME/Developer/llm/benchmarks/artifacts/2026-12-30-ezh-task20-judges"
mkdir -p "$OUT"
git -C "$HOME/Developer/ezh" show 69382aa:docs/tasks/20-toolstrip-hints-and-tooltips.md > "$OUT/task-spec.md"
git -C "$HOME/Developer/ezh" diff 69382aa..362ad18 > "$OUT/diff-A.patch"
git -C "$HOME/Developer/ezh" diff 69382aa..733bd14 > "$OUT/diff-B.patch"
git -C "$HOME/Developer/ezh" diff 69382aa..98203fb > "$OUT/diff-C.patch"
git -C "$HOME/Developer/ezh" diff 69382aa..8bbce63 > "$OUT/diff-D.patch"
git -C "$HOME/Developer/ezh" diff 69382aa..ba3e897 > "$OUT/diff-E.patch"
```
