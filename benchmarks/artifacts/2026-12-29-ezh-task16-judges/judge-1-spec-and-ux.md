# Независимое слепое ревью — Судья №1 (полнота ТЗ, UX и крайние случаи)

## Сводная таблица оценок (0..10)

| Критерий | Макс. | A | B | C |
| :--- | :---: | :---: | :---: | :---: |
| ТЗ и полнота | 4.0 | **3.5** | **2.4** | **2.9** |
| Регрессии и безопасность | 2.0 | **1.6** | **1.2** | **1.4** |
| Архитектура и минимальность | 2.0 | **1.7** | **1.3** | **1.6** |
| Тесты и документация | 2.0 | **1.8** | **1.4** | **1.3** |
| **Итого** | **10.0** | **8.6** | **6.3** | **7.2** |

**Выбор победителя для PR: Кандидат A** (наиболее полный, стабильный и готовый к слиянию патч без сломанных базовых сценариев).

---

## Матрица покрытия ТЗ (`task-spec.md`)

| Требование / AC | A | B | C |
| :--- | :--- | :--- | :--- |
| `:diff <fileA> <fileB>` (unified & side-by-side) | Да, off-core | Да, **на core-горутине** | Да, off-core (без резолва `project.root`) |
| `:diff <refA> <refB>` | Да, off-core | Да, off-core | Да, off-core |
| `:diff <refA>` (1 аргумент) | Да (`refA` vs worktree) | Да (`file vs buffer` или `ref vs worktree`) | **Сломано** (передаёт `""` в `git diff`) |
| `:diff` (0 аргументов) | Да (`HEAD` vs worktree) | Да (`HEAD` vs worktree для активного файла) | Да (`HEAD` vs worktree) |
| `:diffthis` без потери изменений буфера | Да, off-core | Да, **на core-горутине** | Да, off-core |
| Навигация `]h`/`[h` | Да (явный `hunkPrefix` + `]`/`[`) | Частично (только `]`/`[`, `h` игнорируется) | Частично (только `]`/`[`, `h` игнорируется) |
| Toggle unified ↔ side-by-side | `Tab` / `v` / `V` / `м` / `М` | `d` / `D` / `в` / `В` | `t` / `T` / `е` / `Е` |
| Закрытие `q` / `Esc` | Да (`q`/`Q`/`й`/`Й`/`<Esc>`) | Да (`q`/`Q`/`й`/`Й`/`<Esc>`) | Да (`q`/`Q`/`й`/`Й`/`<Esc>`) |
| Открытие из Git tile | `Compare with <current>` | `Compare with current` | `Compare with current` |
| Открытие из Project tree | `Diff with HEAD` (в git-репо) | `Diff with buffer` (только для открытых табов) | `Compare with current buffer` (любой файл) |
| Off-core вычисление (git и файлы) | Да (все 3 режима) | Частично (только git refs) | Да (отдельный `serveDiff` воркер) |
| Zero-alloc рендер | Да (проверено для unified и side-by-side) | Да (проверено для unified и side-by-side) | Проверено только для unified |
| Переиспользование `review.go` / `git_ui.go` | Да (`reviewDiff`) | Да (`reviewDiff`) | Отдельный `diffViewState` (но `git.UnifiedDiff`/`DiffTexts` вынесены в `internal/git`) |
| `docs/ARCHITECTURE.md` и `docs/git.md` | Да + `internal/core/help.go` | Да + `internal/core/help.go` | Да (но `help.go` не обновлён) |

---

## Подробный разбор кандидатов

### Кандидат A — **8.6 / 10** (Победитель)

- **ТЗ и полнота (3.5/4.0):**
  - Все команды работают корректно: `:diff <fileA> <fileB>`, `:diff [refA] [refB]` (0, 1 и 2 аргумента), `:diffthis` (`diff-A.patch:L395-L443`).
  - Файловые и буферные сравнения работают и вне git-репозитория: `collectGit` и `handleGit` явно пропускают `GitDiffFiles`/`GitDiffBuffer` при `s.git == nil` (`diff-A.patch:L1383-L1405`).
  - Настоящее спаривание `-`/`+` строк в side-by-side (`diff-A.patch:L255-L275`) независимо от порядка вывода `lineDiff`, с фиксированной шириной колонок `half := max((g.W-1)/2, 1)` (`diff-A.patch:L472`).
  - На пустом diff отображает `(no changes)` в обоих режимах (`diff-A.patch:L231-L235`).
  - Удобный UX с поддержкой русской раскладки (`й`, `ъ`, `х`, `м`) и явным `hunkPrefix` для `]h`/`[h` (`diff-A.patch:L302-L347`).
- **Регрессии и безопасность (1.6/2.0):**
  - **Дефект (средний):** в `buildDiffView` (`diff-A.patch:L261-L266`) цикл спаривания строк ханка проверяет только `lines[i][0] != ' '` и `lines[i][0] == '-'`, отправляя всё остальное в `ins` (`+`). При multi-file `git diff` метастроки следующего файла (`diff --git`, `index`, `---`, `+++`) и строка `\ No newline at end of file` оказываются внутри `h.dispEnd` предыдущего ханка и в side-by-side отображаются как добавленные строки с отрезанным первым символом.
  - **Дефект (низкий):** в `loadFileDiff`/`loadBufferDiff` (`diff-A.patch:L1416-L1447`) нет лимита размера файла и проверки на бинарные файлы / `IsRegular()`.
  - **Недостаток (низкий):** в `ReviewMouse` для `reviewDiff` нет прокрутки колесом мыши (`diff-A.patch:L1028-L1030`).
- **Архитектура и минимальность (1.7/2.0):**
  - Чистое переиспользование `reviewState` через `reviewDiff`, без создания параллельного overlay и отдельной горутины.
  - Все I/O операции (и `git diff`, и `os.ReadFile`, и `core.UnifiedDiffLines`) выполняются вне core-горутины (`diff-A.patch:L1416-L1479`).
  - Мелкое замечание: `formatUnified` (`diff-A.patch:L147-L162`) пересчитывает `oldStart`/`newStart` проходом от `0` до `start` на каждый ханк (O(H·N) на больших диффах с множеством ханков).
- **Тесты и документация (1.8/2.0):**
  - Наиболее полное покрытие: `internal/core/diff_test.go`, `internal/git/git_test.go` (`TestDiffRefs`), `internal/server/diff_test.go` (`TestDiffRefsEndToEnd`, `TestDiffThisEndToEnd`).
  - Zero-alloc проверен для обоих режимов (`TestDiffViewRenderDoesNotAllocate`).
  - Обновлены `docs/ARCHITECTURE.md`, `docs/git.md`, `docs/tasks/16-general-diff-view.md`, `docs/tasks/README.md` и `internal/core/help.go`.

### Кандидат C — **7.2 / 10**

- **ТЗ и полнота (2.9/4.0):**
  - **Критический баг:** `:diff <refA>` (1 аргумент) вызывает `c.openDiffRefs(fields[0], "", ...)` (`diff-C.patch:L218`), а `git.Repo.DiffRefs` (`diff-C.patch:L854-L865`) в ветке `else` делает `args = append(args, oldRef, newRef)` — в `git diff` уходит пустой аргумент `""`, что ломает команду.
  - **Серьёзный UX-баг (side-by-side):** в `appendSideBySideRows` (`diff-C.patch:L386-L404`) спаренная строка получает `row.kind = diffRowRemoved`. В `renderDiffRow` (`diff-C.patch:L528-L535`) правая (добавленная) колонка этой строки рисуется с тем же красным стилем `th.GitDeleted` и маркером **`-`** (`markerForDiff(diffRowRemoved)`) вместо зелёного `+`.
  - **Дефект (средний):** относительные пути в `:diff <fileA> <fileB>` не резолвятся относительно `c.project.root` или директории активного файла (`diff-C.patch:L247-L256`).
  - **Дефект (низкий):** при пустом diff нажатие `t` (переключение layout) вызывает `buildDiffRows`, который очищает `c.diff.rows`, не восстанавливая `(no changes)` (`diff-C.patch:L438-L441`) — экран становится пустым.
  - Сильные стороны UX: состояния `Loading…` и `error` прямо в окне diff-вида, прокрутка колесом мыши, открытие `:` из diff-вида, `Compare with current buffer` для любого файла в дереве проекта.
- **Регрессии и безопасность (1.4/2.0):**
  - Единственный кандидат с защитой от огромных и не-обычных файлов: `readDiffFile` проверяет `fi.Mode().IsRegular()` и `fi.Size() > maxDiffBytes` (8 MiB) (`diff-C.patch:L1097-L1112`).
  - Есть `diffGeneration` / `id` для отбрасывания устаревших ответов (`diff-C.patch:L284-L286`).
  - Незначительный side-effect: `renderDiff` мутирует `c.diff.footer` в ветках `loading`/`err` (`diff-C.patch:L480-L497`).
- **Архитектура и минимальность (1.6/2.0):**
  - Отличный рефакторинг: `UnifiedDiff` и `DiffTexts` вынесены в `internal/git/diff.go`, убрано дублирование из `internal/core/review.go`.
  - Выделен отдельный overlay `diffViewState` и отдельный воркер `serveDiff` вместо переиспользования `reviewState` (отступает от рекомендации ТЗ переиспользовать `review.go`, но код чистый и изолированный).
- **Тесты и документация (1.3/2.0):**
  - Хорошие юнит-тесты для `git.UnifiedDiff`/`DiffTexts` (включая fallback для больших входов), базовые тесты в `core/diffview_test.go` и `server/diff_test.go`.
  - Не хватает тестов на `:diff <single-ref>` (не пойман баг с `""`), на `git.DiffRefs`, на side-by-side рендер/аллокации и на конфликтный сценарий.
  - `internal/core/help.go` не обновлён.

### Кандидат B — **6.3 / 10**

- **ТЗ и полнота (2.4/4.0):**
  - **Нарушение ТЗ (архитектура):** `:diff <fileA> <fileB>` (`openFileDiff`, `diff-B.patch:L218-L231`), `:diff <file>` и `:diffthis` (`diff-B.patch:L161-L176`) выполняют `os.ReadFile` и `lineDiff` **синхронно на core-горутине**, что прямо противоречит требованию *"Compute diffs off the core goroutine when invoking git or reading large files from disk"*.
  - **Серьёзный UX-дефект (side-by-side):** строки не спариваются (`-old` и `+new` идут на разных строках), а `padW` считается по максимуму всего файла до `diffSideCap = 200` (`diff-B.patch:L355-L386`). На терминалах шириной 80–120 символов при любой длинной строке в файле правая колонка уезжает за край экрана, а горизонтальной прокрутки нет.
  - **Дефект (средний):** в `renderDiffFooter` при `footerRows == 1` (`diff-B.patch:L1106-L1119`) пропущен разделитель между `c.review.status` и первой подсказкой (`]h/[h hunks`).
- **Регрессии и безопасность (1.2/2.0):**
  - **Критический баг в `parseUnifiedOps` (`diff-B.patch:L270-L295`):** флаг `seenHunk` после первого `@@` навсегда остаётся `true`. При multi-file `git diff` строки `--- a/file2` и `+++ b/file2` второго файла парсятся как реальные удалённые/добавленные строки кода, а заголовки `diff --git`/`index` отбрасываются — границы и имена файлов теряются.
  - Нет лимита размера файлов и детекта бинарников.
- **Архитектура и минимальность (1.3/2.0):**
  - Хорошо переиспользует `reviewState` (`reviewDiff`) и `selectHunk`, есть поддержка колеса мыши.
  - Но синхронный файловый I/O на core-горутине и нерабочий на длинных строках side-by-side сильно снижают ценность подхода.
- **Тесты и документация (1.4/2.0):**
  - Хороший набор тестов в `internal/core/diff_test.go` (включая конфликт, no changes, zero-alloc для обоих режимов) и `TestServerDiffCommandComparesRefs` в `internal/server/git_test.go`.
  - Нет теста на `git.DiffRefs` и на multi-file `git diff`.
  - Обновлены `docs/ARCHITECTURE.md`, `docs/git.md` и `internal/core/help.go`.

---

## Итоговая рекомендация

Для слияния в PR рекомендуется **Кандидат A** (8.6/10).

Перед или после мержа в A стоит точечно доработать:
1. В `buildDiffView` (`internal/core/diff.go`) отфильтровывать/корректно обрабатывать `\ No newline at end of file` и метастроки `diff --git` / `index` / `---` / `+++` между файлами в multi-file diff, чтобы они не попадали в `+`-ветку side-by-side.
2. Позаимствовать у C проверку `IsRegular()` и лимит размера файла (`maxDiffBytes`) в `loadFileDiff`/`loadBufferDiff` (и базовый детект бинарника по `\x00`).
3. Добавить прокрутку колесом мыши в `ReviewMouse` для `reviewDiff`.
