# Reproduce: финальное сравнение 6 `PASS`-веток (`15-tile-shortcuts`)

- **Дата:** 2026-12-28
- **Репозиторий:** `$HOME/Developer/ezh` (базовый коммит `f7b09f9`)

## Команды проверки и сравнения

```bash
cd "$HOME/Developer/ezh"

# 1. Статистика всех 6 PASS-веток
for br in \
  exp/ezh-task15-muse-effort/muse-q4-high-pi-rpc__15-tile-shortcuts \
  exp/ezh-task15-strata-128k/strata-128k-pi-rpc__15-tile-shortcuts \
  exp/ezh-task15-thinking-plan/qwen4-thinkingless-pi-rpc__15-tile-shortcuts \
  exp/ezh-task15-model-pool/strata-128k-low-pi-rpc__15-tile-shortcuts \
  exp/ezh-task15-thinking-plan/qwen4-low-preserve-pi-rpc__15-tile-shortcuts \
  exp/ezh-task15-muse-effort/muse-q4-low-pi-rpc__15-tile-shortcuts; do
  echo "=== $br ==="
  git log -n 1 --oneline "$br"
  git diff --shortstat "f7b09f9..$br"
done

# 2. Полный diff победителя (7f43a9b)
git show 7f43a9b

# 3. Проверка ключевых файлов конкурентов
git diff f7b09f9..c972080 -- internal/core/core.go
git show c972080:internal/core/tile_shortcuts.go
git diff f7b09f9..7f43a9b -- internal/core/toolstrip.go

# 4. Независимые проверки из independent-audit.md
# - gofmt / go vet / go test -race в detached worktree на каждом из 6 коммитов
for c in 285d272 35fb6c1 7f43a9b 0edb0ba 9f150bb c972080; do
  git worktree add --detach /tmp/ezh-reg-check "$c"
  (cd /tmp/ezh-reg-check && go vet ./internal/core/... && go test -race -count=1 ./internal/core/...)
  git worktree remove --force /tmp/ezh-reg-check
done

# - Анонимные диффы для слепого судьи (без имён моделей и коммит-месседжей)
git show f7b09f9:docs/tasks/15-tile-shortcuts.md > /tmp/task-spec.md
git diff f7b09f9..285d272 > /tmp/candidate-A.diff
```
