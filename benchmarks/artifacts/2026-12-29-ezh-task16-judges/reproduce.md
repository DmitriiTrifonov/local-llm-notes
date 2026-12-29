# Reproduce: двухэтапное слепое судейство `16-general-diff-view`

- **Дата:** 2026-12-29
- **Базовый коммит (`$HOME/Developer/ezh`):** `88b0e86`
- **Кандидаты (обезличенные перед судейством):** `a5296da` (`A`), `3b86fc6` (`B`), `28f4dfa` (`C`)

## Экспорт обезличенных диффов

```bash
OUT="benchmarks/artifacts/2026-12-29-ezh-task16-judges"
mkdir -p "$OUT"
git -C "$HOME/Developer/ezh" show 88b0e86:docs/tasks/16-general-diff-view.md > "$OUT/task-spec.md"
git -C "$HOME/Developer/ezh" diff 88b0e86..a5296da > "$OUT/diff-A.patch"
git -C "$HOME/Developer/ezh" diff 88b0e86..3b86fc6 > "$OUT/diff-B.patch"
git -C "$HOME/Developer/ezh" diff 88b0e86..28f4dfa > "$OUT/diff-C.patch"
grep -inE "strata|qwen|ud35|muse|llama|exp/ezh|pi-rpc" "$OUT"/diff-*.patch || echo "CLEAN"
```

## Протокол судейства

1. **Этап 1 (параллельно, 3 изолированных субагента):** каждый читает *только* `task-spec.md` и `diff-A/B/C.patch`, пишет собственный отчёт:
   - [judge-1-spec-and-ux.md](./judge-1-spec-and-ux.md)
   - [judge-2-architecture-and-safety.md](./judge-2-architecture-and-safety.md)
   - [judge-3-tests-and-maintainability.md](./judge-3-tests-and-maintainability.md)
2. **Этап 2 (отдельный мета-судья):** читает *только* `task-spec.md` и 3 отчёта судей, пишет [final-pr-decision.md](./final-pr-decision.md).
3. **Этап 3 (раскрытие ключа):** [mapping-and-cost.md](./mapping-and-cost.md).
