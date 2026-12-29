# Отчёт слепого судьи №2 (архитектура, минимальность, регрессии, безопасность, alloc-free рендер)

- **Задача:** [task-spec.md](task-spec.md) — `16 — General Diff View (Files & Branches)`
- **Просмотренные файлы (строгая изоляция):** `task-spec.md`, `diff-A.patch`, `diff-B.patch`, `diff-C.patch`
- **Фокус оценки:** переиспользование существующих механизмов репозитория (`review.go`, `changeset.go`, `lineDiff`, `git`, `server`), минимальность и чистота правок в `core.go`/`review.go`/`server/`, отсутствие регрессий/гонок/argument injection/path traversal/nil-bounds panics, отсутствие аллокаций на hot-path рендера.

## 1. Итоговая таблица оценок

| Критерий | Вес | A | B | C |
| :--- | :---: | :---: | :---: | :---: |
| ТЗ и полнота | 0..4.0 | **3.3** | 2.8 | 2.7 |
| Регрессии и безопасность | 0..2.0 | **1.4** | 1.3 | 1.3 |
| Архитектура и минимальность | 0..2.0 | **1.8** | 1.4 | 1.1 |
| Тесты и документация | 0..2.0 | **1.7** | 1.5 | 1.2 |
| **Итого** | **0..10.0** | **8.2** | **7.0** | **6.3** |

**Победитель для PR:** **A** (`8.2 / 10.0`) — при условии точечной доводки 4 небольших дефектов/рисков (см. раздел 5).

---

## 2. Сравнительная матрица по ключевым критериям

| Аспект | A | B | C |
| :--- | :--- | :--- | :--- |
| Переиспользование `internal/core/review.go` | **Да** (`reviewDiff`) | **Да** (`reviewDiff`) | Нет (новый 464-строчный `diffview.go` + поля в `Core`) |
| Переиспользование diff-алгоритма | **Да** (`lineDiff`) | **Да** (`lineDiff` + `hunkRanges`) | **Да** (выносит `git.UnifiedDiff` в `internal/git/diff.go`, хорошо) |
| Вычисление file/buffer diff вне core-горутины | **Да** (`loadFileDiff`/`loadBufferDiff` в `server/git.go`; см. риск с `session.go`) | **Нет** (`os.ReadFile` и `lineDiff` прямо на core-горутине) | **Да** (отдельный `serveDiff` воркер) |
| Защита от больших / нерегулярных файлов | Нет | Нет | **Да** (`IsRegular()` + `maxDiffBytes = 8 MiB`) |
| Защита от argument injection (`refA`/`refB` в `DiffRefs`) | Нет (`--` только для `path`) | Нет (`--` только для `path`) | Нет (`--` только для `path`) |
| Настоящий side-by-side (парные строки `-`/`+`) | **Да** (независимо от порядка `-`/`+`) | Нет (строки `-` и `+` идут раздельно, `diffSideCap=200`) | Частично (ломается на `+` перед `-`, красит обе стороны красным, баг ширины) |
| Alloc-free рендер (steady state) | **Да** (unified и side-by-side) | **Да** (unified и side-by-side) | **Да** (но с багом смещения колонок в `renderDiffNumber`) |
| Игнорирование устаревших ответов (generation ID) | Нет | Нет | **Да** (`diffGeneration` / `req.ID`) |
| Сохранение `Ctrl-q d` detach в diff-виде | **Да** | **Да** | Нет |
| Минимальность инвазивных правок | **Высокая** | **Высокая** | Низкая (новые goroutine, chan, WaitGroup, `core.go`/`layout.go`/`mouse.go`/`session.go`) |

---

## 3. Подробный разбор кандидатов

### Кандидат A — 8.2 / 10.0

**Сильные стороны:**
- **Лучшее соответствие архитектуре репозитория:** переиспользует `reviewState` в `internal/core/review.go` (новый `reviewDiff`), `changesetHunk` (добавлены только `sideStart`, `sideEnd`), `lineDiff`, `ReviewKey`, `ReviewMouse`, `ActiveReview`, `renderReview`, `renderReviewFooter`. Новых горутин, каналов или полей на `Core` вне `reviewState` нет (`diff-A.patch:101-112`, `diff-A.patch:1032-1042`).
- **Асинхронная обработка всех режимов:** `GitDiffFiles`, `GitDiffRefs`, `GitDiffBuffer` вынесены в `internal/server/git.go` (`diff-A.patch:1475-1545`).
- **Корректный side-by-side:** `buildDiffView` собирает подряд идущие изменённые строки и склеивает `dels`/`ins` независимо от порядка (`-`/`+` или `+`/`-`), а `renderDiffRows` рисует левую и правую колонки разными цветами с разделителем `│` и точным расчётом ширины `g.W-half-1` (`diff-A.patch:265-295`, `diff-A.patch:455-505`).
- **Alloc-free рендер:** все строки и пары строятся один раз при открытии; `TestDiffViewRenderDoesNotAllocate` проверяет оба режима (`unified` и `side-by-side`).
- **Обработка `Ctrl-q d` detach** сохранена (`diff-A.patch:315-322`).
- **Документация и тесты:** обновлены `docs/ARCHITECTURE.md`, `docs/git.md`, `internal/core/help.go`, `docs/tasks/16-general-diff-view.md`, `docs/tasks/README.md`. Есть `TestDiffRefs` в `internal/git`, юнит-тесты в `internal/core/diff_test.go` и сквозные `TestDiffRefsEndToEnd` / `TestDiffThisEndToEnd` через реальный сокет.

**Найденные дефекты и риски:**
1. **Риск в `internal/server/git.go` / `session.go` (вне git-репозитория):** `diff-A.patch` обновляет проверки `s.git == nil` в `collectGit` и `handleGit` (`diff-A.patch:1410-1435`), но **не меняет `internal/server/session.go`**. Если `serveGit()` запускается только при `s.git != nil`, запросы `GitDiffFiles` / `GitDiffBuffer` вне git-репозитория лягут в буферизованный канал `s.gitReqs` и никогда не обработаются. (Необходимо проверить `session.go` при мерже и добавить соответствующий e2e-тест вне git-репо.)
2. **Argument injection в `git.Repo.DiffRefs` (`diff-A.patch:1138-1155`):** `refA` и `refB` передаются в `git diff` без `--end-of-options` и без проверки на ведущий `-` (хотя `path` корректно отделён через `--`).
3. **Нет лимита размера и проверки `IsRegular()` в `loadFileDiff` / `loadBufferDiff` (`diff-A.patch:1480-1505`):** `os.ReadFile` может прочитать произвольно большой файл (или заблокироваться на FIFO/устройстве). В `diffExists` проверяется только `!info.IsDir()`.
4. **Классификация `\ No newline at end of file` в `buildDiffView` (`diff-A.patch:273-290`):** строка начинается с `'\\'`, что удовлетворяет `line[0] != ' '` и `line[0] != '-'`, поэтому попадает в ветку `else` и отображается в side-by-side как добавленная строка (`+`).
5. **Мёртвые переменные и O(N×H) в `formatUnified` (`diff-A.patch:162-215`):** `oldLine`/`newLine` инкрементируются, но не читаются; `oldStart`/`newStart` пересчитываются с нуля (`for k := 0; k < start; k++`) на каждом ханке.
6. **Линейный поиск ханка на каждую строку рендера:** `renderDiffRows` вызывает `c.diffHunkAtRow(idx)` (O(rows × hunks) за кадр). Аллокаций нет, но на тысячах ханков стоит заменить на курсор/бинарный поиск.
7. **Перезапись `c.git.req`:** если вызвать `:diff` до того, как `collectGit` заберёт предыдущий запрос, старый молча потеряется.
8. **Нестандартный порядок `+` перед `-` в `UnifiedDiffLines`:** наследуется от `lineDiff` (зафиксировано в `TestUnifiedDiffLinesModel`, `diff-A.patch:522-540`).
9. **Мелкие пробелы в тестах:** `TestDiffThisEndToEnd` не имитирует внешнюю перезапись файла на диске (только правку в буфере); `os.Stat` вызывается на core-горутине в `diffExists`.

---

### Кандидат B — 7.0 / 10.0

**Сильные стороны:**
- Очень компактный и чистый дифф, максимально переиспользующий `reviewState`, `lineDiff`, `hunkRanges`, `selectHunk` (правки в `changeset.go` минимальны) и `renderReview` (`diff-B.patch:90-108`, `diff-B.patch:920-1060`).
- `renderReview` и `renderDiffFooter` работают без аллокаций в steady state; `TestDiffRenderDoesNotAllocate` проверяет оба режима на 200 строках.
- Есть явный тест на конфликт внешнего редактирования `TestDiffThisConflictKeepsChanges` (`diff-B.patch:660-685`).
- Сохранены `Ctrl-q d` и переиспользование палитры.

**Найденные дефекты и риски:**
1. **Нарушение архитектурного требования ТЗ — синхронный I/O и diff на core-горутине (`diff-B.patch:155-235`):** `diffThis`, `diffProjectFile`, `diffFileVsBuffer`, `openFileDiff` вызывают `os.ReadFile` и `lineDiff` прямо на core-горутине без лимита размера и без проверки `IsRegular()`. Большой файл заморозит редактор и всех клиентов.
2. **Порча многофайлового `git diff` в `parseUnifiedOps` (`diff-B.patch:265-295`):** флаг `seenHunk` становится `true` после первого ханка первого файла; дальше заголовки `--- a/other.go` и `+++ b/other.go` следующих файлов начинаются с `'-'`/`'+'` и ошибочно попадают в контент как удалённые/добавленные строки. Строки `diff --git` и `index` отбрасываются — имена файлов теряются.
3. **Неполноценный side-by-side (`diff-B.patch:340-360`):** `diffSideLine` выводит `-old` и `+new` на **разных** строках (а не рядом), склеивает их одной строкой с `strings.Repeat(" ", w)` и `diffSideCap = 200`, из-за чего на обычном терминале (80–120 колонок) правая колонка уходит за экран.
4. **Argument injection в `git.Repo.DiffRefs` (`diff-B.patch:1138-1155`):** нет `--end-of-options` / проверки на ведущий `-` у `refA`/`refB`.
5. **Пустой diff в `loadRefDiff` (`diff-B.patch:1196`):** `strings.Split(strings.TrimRight("", "\n"), "\n")` даёт `[]string{""}` вместо `nil`.
6. **Переключение вида клавишей `d` вместо `Tab`/`v`**, нет прямого юнит-теста `git.Repo.DiffRefs`.
7. **Слабый ассерт в `TestDiffRefTextParsesUnifiedOutput`:** проверяется `||` вместо `&&` для строк замены.

---

### Кандидат C — 6.3 / 10.0

**Сильные стороны:**
- **Отличное переиспользование на уровне модели данных:** `unifiedDiff` / `diffLines` вынесены из `internal/core/review.go` в `internal/git/diff.go` (`git.UnifiedDiff`), `review.go` переиспользует их, а `git.DiffTexts` возвращает ту же модель `[]git.FileDiff` / `Hunk` / `Line`, что и `git.ParseDiff` (`diff-C.patch:820-990`).
- **Лучшая защита файлового I/O:** `readDiffFile` проверяет `fi.Mode().IsRegular()` и `fi.Size() > maxDiffBytes` (8 MiB) вне core-горутины (`diff-C.patch:1100-1120`).
- **Защита от гонки устаревших ответов:** `diffGeneration` / `req.ID` игнорируют запоздалые результаты (`diff-C.patch:260-280`), есть состояния `loading` и `err`.
- **Отдельный воркер `serveDiff`:** гарантированно работает даже при `s.git == nil`.

**Найденные дефекты и риски:**
1. **КРИТИЧЕСКИЙ баг в `renderDiffNumber` (`diff-C.patch:490-510`):** цикл `for range width` инкрементирует `x` на `width`, а затем функция использует `x + width` снова:
   - при `number <= 0` возвращает `origX + width` (5 колонок);
   - при `number > 0` рисует число по `origX + 2*width - len` и возвращает `origX + 2*width` (10 колонок!).
   Это сдвигает все строки с номерами на лишние 5 колонок относительно заголовков файлов/ханков и пустых половин в side-by-side.
2. **КРИТИЧЕСКИЙ баг в `git.Repo.DiffRefs` для `:diff <refA>` (1 аргумент) (`diff-C.patch:183`, `diff-C.patch:860-875`):** при `oldRef="main"`, `newRef=""` условие `oldRef == "" && newRef == ""` ложно, и в `git diff` передаётся пустая строка `""` → `fatal: ambiguous argument ''`.
3. **Нарушение требования не дублировать `review.go`:** добавлен новый 464-строчный `internal/core/diffview.go`, дублирующий overlay, рендер, навигацию по ханкам, футер, скролл и обработку мыши/клавиатуры, плюс новый воркер, канал, `WaitGroup` и 3 поля в `Core` (`diff-C.patch:85-115`, `diff-C.patch:1230-1373`).
4. **Баги side-by-side в `appendSideBySideRows` и `renderDiffRow` (`diff-C.patch:360-395`, `diff-C.patch:470-480`):**
   - парность работает только для `-` перед `+`, но `git.UnifiedDiff` выдаёт `+` перед `-`, поэтому замены не склеиваются;
   - на спаренной строке обе стороны рисуются стилем `GitDeleted` (красный) и маркером `- `;
   - `g.Text(x+2, y, half, row.left, style)` передаёт `half` (при `x >= 5`), не учитывая смещение, что переполняет разделитель `│`.
5. **Argument injection в `git.Repo.DiffRefs`:** нет `--end-of-options` / проверки на ведущий `-`.
6. **Баг в `allowRefs` fallback (`diff-C.patch:1070-1075`):** реальная ошибка `diffFiles` (например, `too large to diff` или `permission denied`) молча заменяется ошибкой `git diff`.
7. **Относительные пути в `:diff a b`** резолвятся относительно cwd сервера, а не `c.project.root`.
8. **В `diffKey` потеряна обработка `<C-q> d` detach** (`diff-C.patch:395-425`).
9. **Возможный nil-deref `c.doc.Path`** в `projectActionCompare` (`diff-C.patch:805-812`, хотя в `diffThis` проверка `c.doc == nil` есть).
10. **Утечка памяти в `CloseDiff()`:** `c.diff.files` не очищается при закрытии.
11. **Фиктивный e2e-тест `waitDiffTitle` (`diff-C.patch:1143-1185`):** проверяет подстроку `"a.txt vs b.txt"`, которая выставляется синхронно ещё в `beginDiff` (в состоянии `loading`), поэтому тест завершается до окончания работы воркера и не проверяет результат диффа.
12. **`internal/core/help.go` не обновлён.**

---

## 4. Итоговый выбор и чеклист перед мержем (для A)

Для PR выбираю **кандидата A (`8.2 / 10.0`)**: он лучше всех соблюдает требования ТЗ по архитектуре (минимальные правки, прямое переиспользование `review.go` / `changeset.go` / `lineDiff`, честный off-core расчёт всех режимов, настоящий парный side-by-side и alloc-free рендер) и не содержит критических багов рендера или команд, как в C, либо синхронного I/O на core-горутине, как в B.

**Рекомендации для доводки A перед мержем:**
1. Проверить в `internal/server/session.go`, запускается ли `serveGit()` при `s.git == nil`; если нет — обеспечить обработку `GitDiffFiles`/`GitDiffBuffer` вне git-репо и добавить e2e-тест.
2. В `internal/git/diff.go` (`DiffRefs`) добавить `--end-of-options` или отклонять `refA`/`refB`, начинающиеся с `-`.
3. В `internal/server/git.go` (`loadFileDiff`/`loadBufferDiff`) добавить проверку `fi.Mode().IsRegular()` и лимит размера (по аналогии с `maxDiffBytes` у C).
4. В `internal/core/diff.go` (`buildDiffView`) не классифицировать строки `\ No newline at end of file` как `+` в side-by-side; в `formatUnified` убрать мёртвые `oldLine`/`newLine` и O(N×H) пересчёт `oldStart`/`newStart`.
5. Дополнить `TestDiffThisEndToEnd` сценарием внешнего конфликта на диске (файл изменился после правки буфера).
