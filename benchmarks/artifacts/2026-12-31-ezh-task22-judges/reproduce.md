# Воспроизведение: слепое судейство `22-acp-queue-and-steer`

- **Дата:** 2026-12-31
- **Base commit (`$HOME/Developer/ezh`):** `38c1fe4`

```bash
OUT="benchmarks/artifacts/2026-12-31-ezh-task22-judges"
mkdir -p "$OUT"
git -C "$HOME/Developer/ezh" show 38c1fe4:docs/tasks/22-acp-queue-and-steer.md > "$OUT/task-spec.md"
git -C "$HOME/Developer/ezh" diff 38c1fe4..ed60ba4 > "$OUT/diff-A.patch"
git -C "$HOME/Developer/ezh" diff 38c1fe4..5497483 > "$OUT/diff-B.patch"
git -C "$HOME/Developer/ezh" diff 38c1fe4..7c54c2e > "$OUT/diff-C.patch"
git -C "$HOME/Developer/ezh" diff 38c1fe4..92103e4 > "$OUT/diff-D.patch"
# Проверка отсутствия утечек имён моделей/веток
grep -iE "strata|muse|qwen|ud35|nemotron|glimmer" "$OUT"/diff-*.patch || echo "CLEAN: 0 leaks"
```

Три независимых read-only subagent'а получили только `task-spec.md` и `diff-A..D.patch` с разными линзами (ТЗ/UX, Архитектура/Гонки/Безопасность, Тесты/Сопровождение). Ключ `A..D` раскрыт только после получения всех трёх отчётов.
