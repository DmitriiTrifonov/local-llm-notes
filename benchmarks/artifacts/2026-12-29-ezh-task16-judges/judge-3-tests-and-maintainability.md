# Независимый слепой судья №3 — Качество тестов, читаемость, поддерживаемость и готовность к PR

**Объект оценки:** анонимные диффы `diff-A.patch`, `diff-B.patch`, `diff-C.patch` по ТЗ [task-spec.md](task-spec.md) (задача `16 — General Diff View (Files & Branches)`).  
**Фокус:** полнота/устойчивость тестов (в т.ч. конкурентность и edge cases), читаемость и идиоматичность Go, отсутствие мёртвого кода, точность документации и готовность к вливанию в PR.

---

## Итоговая таблица оценок (0..10)

| Критерий | Макс. | Кандидат A | Кандидат B | Кандидат C |
| :--- | :---: | :---: | :---: | :---: |
| ТЗ и полнота | 4.0 | **3.2** | 2.6 | 2.7 |
| Регрессии и безопасность | 2.0 | 1.4 | 1.3 | **1.6** |
| Архитектура и минимальность | 2.0 | 1.5 | 1.4 | **1.6** |
| Тесты и документация | 2.0 | **1.6** | 1.1 | 0.9 |
| **ИТОГО** | **10.0** | **7.7** | **6.4** | **6.8** |

**Победитель для PR:** **Кандидат A (7.7 / 10.0)**.  
Он единственный кандидат без гонок данных в серверных тестах, с самым широким покрытием core/git/server, честным paired side-by-side (работающим даже при порядке `+` перед `-`), полной документацией (включая `quickHelp` и `help.go`) и аккуратным переиспользованием `internal/core/review.go`. Перед merge требует нескольких локальных правок (главная — работа файлового/буферного диффа вне git-репозитория в `session.go`).

---

## Разбор Кандидата A (7.7 / 10.0)

### Что сделано хорошо
- **Лучшее тестовое покрытие среди всех кандидатов:**
  - `internal/core/diff_test.go` (15 тестов): проверяет модель `UnifiedDiffLines`, множественные ханки, парсинг и склейку `-`/`+` в `diffRow{kind: 'x'}`, пустой diff, навигацию `]h`/`[h`/`]` с wrap-around и `]j`, переключение `<Tab>`/`v`, закрытие `q`/`<Esc>`, сохранность буфера/диска, **zero-alloc рендер в обоих режимах (unified и side-by-side)**, разбор `:diff` (2 файла, 0/1/2 рефа, fallback к рефам), `:diffthis` (dirty-буфер и ошибка для безымянного буфера), а также `ReviewNone` на все клавиши.
  - `internal/git/git_test.go`: `TestDiffRefs` (два бранча, фильтр по пути, diff с worktree при пустом `refB`).
  - `internal/server/diff_test.go`: 2 полноценных E2E-теста (`TestDiffRefsEndToEnd`, `TestDiffThisEndToEnd`) через реальный сокет и `proto.MethodBufferEdit`. Важная деталь: **единственный кандидат, который корректно использует `sess.call(...)` со снимком `diffSnapshot`**, без гонок данных на локальных переменных. Проверяет реальный отрендеренный текст экрана через `renderCoreText`, а не только заголовок окна.
- **Документация:** точно и подробно обновлены `docs/ARCHITECTURE.md` (строка 323 патча — ссылка на реальный тест `TestDiffViewRenderDoesNotAllocate` и поведение склейки `-`/`+`), `docs/git.md`, `docs/tasks/16-general-diff-view.md` (явно зафиксированы отложенные опциональные пункты), `docs/tasks/README.md`, а также **оба** блока в `internal/core/help.go` (`quickHelp` и подробная справка по git).
- **Переиспользование:** аккуратно расширяет `reviewState` (`reviewDiff`) и `changesetHunk` (`sideStart`, `sideEnd`), минимально трогает `internal/core/review.go`. Поддерживает `<C-q> d` detach.
- **Paired side-by-side:** в `buildDiffView` (`diff-A.patch`, строки патча в `internal/core/diff.go`) собирает блок изменённых строк и склеивает `dels` и `ins` независимо от порядка (`+` перед `-` тоже корректно спариваются).

### Проблемы и дефекты (со ссылками на патч)
1. **Вероятное зависание файлового/буферного диффа вне git-репозитория (`internal/server/git.go`, патч не трогает `internal/server/session.go`):**  
   В `collectGit` и `handleGit` добавлен пропуск при `s.git == nil` для `GitDiffFiles`/`GitDiffBuffer`. Однако, как видно по контексту `internal/server/session.go` в `diff-C.patch` (строка `if s.git != nil { ... s.serveGit() }`), воркер `serveGit()` запускается **только** при `s.git != nil`. Вне git-репозитория запросы будут складываться в `s.gitReqs` без читателя, а утверждение в `docs/ARCHITECTURE.md` и `docs/git.md` («работает и вне git-репозитория») оказывается недостоверным.
2. **Неиспользуемые/мёртвые переменные и состояния:**
   - `oldLine, newLine` в `formatUnified` (`internal/core/diff.go` внутри `diff-A.patch`) вычисляются и инкрементируются, но нигде не читаются.
   - `c.review.hunkPrefix` в `diffViewKey` выставляется в `']'`/`'['`, на следующем нажатии сразу обнуляется в `if c.review.hunkPrefix != 0 { c.review.hunkPrefix = 0 }` и **ни разу не влияет на поток управления** (например, `]q` перейдёт к ханку и сразу закроет окно, а `]j` перейдёт и прокрутит).
3. **Пересекающийся контекст в `formatUnified`:** при изменениях на расстоянии 4–6 строк хвостовой контекст предыдущего ханка и головной контекст следующего ханка дублируются (создаются перекрывающиеся `@@`-диапазоны).
4. **Обработка `\ No newline at end of file` в `buildDiffView`:** условие `len(lines[i]) > 0 && lines[i][0] != ' '` классифицирует строку `\ No newline...` в ветку `else` (`ins`), показывая её как добавленную строку в side-by-side.
5. **Отсутствие лимита размера файла** перед `os.ReadFile` в `loadFileDiff` и `loadBufferDiff` (`internal/server/git.go`).
6. **Синхронный `os.Stat` на core-горутине** в `diffCommand` (`diffExists`).
7. **Пробелы в тестах:** нет E2E-теста на `:diff <fileA> <fileB>` и на сессию без git (`s.git == nil`); нет теста на `\ No newline`; нет проверки содержимого ячеек side-by-side-рендера (только `AllocsPerRun`); нет теста на близкие ханки в `formatUnified`.

### Что поправить перед merge (A)
1. Гарантировать обработку `GitDiffFiles`/`GitDiffBuffer` при `s.git == nil` (либо отдельный лёгкий воркер, либо всегда запускать reader для diff-запросов) и добавить серверный тест вне git-репозитория.
2. Добавить лимит размера файла (например, 8 MiB) и проверку `Mode().IsRegular()` в `loadFileDiff`/`loadBufferDiff`.
3. В `buildDiffView` игнорировать строки, начинающиеся с `\`.
4. Почистить мёртвые `oldLine`/`newLine` и `hunkPrefix` (либо реально съедать `h` и корректно обрабатывать префикс `]`/`[`).
5. Сливать соседние ханки в `formatUnified`, если их контекст пересекается.
6. Добавить E2E-тест на `:diff <fileA> <fileB>` и проверку `git.DiffRefs` на `--end-of-options` (защита от рефов вида `-flag`).

---

## Разбор Кандидата B (6.4 / 10.0)

### Что сделано хорошо
- **Самый компактный и читаемый дифф** (1277 строк), минимум шума и без мёртвых переменных.
- **Хорошие юнит-тесты в `internal/core/diff_test.go` (9 тестов):** покрыты `:diff <fileA> <fileB>`, `:diffthis`, явный **конфликтный сценарий** `TestDiffThisConflictKeepsChanges`, отсутствие изменений, парсинг многоханкового git-патча (с `\ No newline`), ошибка вне репозитория, `AllocsPerRun` для **обоих** режимов (`side=false` и `side=true`), контекстное меню веток.
- Честная и понятная документация (`docs/ARCHITECTURE.md`, `docs/git.md`, `docs/tasks/16-general-diff-view.md`, `docs/tasks/README.md`).
- Переиспользует `review.go` (`reviewDiff`), `lineDiff`, `hunkRanges`, `selectHunk`. Поддерживает `<C-q> d` detach.

### Проблемы и дефекты
1. **Гонка данных в серверном тесте (`internal/server/git_test.go`, `TestServerDiffCommandComparesRefs`):**  
   Тест вызывает асинхронный `sess.run(...)`, записывающий в локальные переменные `title`, `lines`, `side`, `hunks`, и **сразу** читает их на горутине теста без синхронизации (`sess.call` не используется). То же повторяется при проверке `d` и `q`. Под `go test -race` это классический data race и источник флапающих тестов.
2. **Чтение файлов на core-горутине (`internal/core/diff.go`):** `diffThis`, `diffProjectFile`, `diffFileVsBuffer` и `openFileDiff` вызывают `os.ReadFile` напрямую на core-горутине без лимита размера файла — прямое нарушение архитектурной заметки в `task-spec.md`.
3. **Потеря имён файлов и `@@`-заголовков в `parseUnifiedOps` (`internal/core/diff.go`):** при многофайловом `:diff main feature` все файлы склеиваются в один плоский список `ops` без разделителей и имён файлов — невозможно понять, к какому файлу относится ханк.
4. **Ненастоящий side-by-side:** `diffSideLine` не склеивает `-` и `+` в одну строку; каждая изменённая строка остаётся на отдельной линии с пустой противоположной колонкой.
5. **Пробелы в тестах и справке:** нет теста на `internal/git.Repo.DiffRefs`, нет теста на многофайловый diff, не добавлена строка в `quickHelp` в `internal/core/help.go`.

### Что поправить перед merge (B)
1. Вынести чтение файлов для `:diff`/`:diffthis` в серверный воркер с лимитом размера.
2. Переписать `TestServerDiffCommandComparesRefs` на `sess.call(...)` для устранения гонки данных.
3. Сохранять заголовки файлов и реальные номера строк/ханков в `parseUnifiedOps`.
4. Реализовать спаривание `-`/`+` в side-by-side.
5. Добавить юнит-тест для `git.Repo.DiffRefs` и запись в `quickHelp`.

---

## Разбор Кандидата C (6.8 / 10.0)

### Что сделано хорошо
- **Лучшая архитектура данных и I/O-безопасность:**
  - Вынес `unifiedDiff` / `diffLines` из `internal/core/review.go` в `internal/git.UnifiedDiff` и добавил `git.DiffTexts`, возвращающий единую модель `[]git.FileDiff`.
  - Отдельный воркер `serveDiff` (`internal/server/diff.go`), запускаемый всегда в `session.go` (работает и без git-репозитория!).
  - Есть `maxDiffBytes = 8 << 20`, проверка `fi.Mode().IsRegular()`, `diffGeneration` для отбрасывания устаревших ответов, состояния `loading` и `err`.
- **Отличные юнит-тесты в `internal/git/git_test.go`:** проверяют точные координаты ханков (`OldStart`/`NewStart`/`OldLines`/`NewLines`) и fallback при >1M ячеек LCS (`TestUnifiedDiffFallsBackForHugeInputs`).
- Вынесенное управление колёсиком мыши (`diffMouse`).

### Проблемы и дефекты
1. **Функциональный баг для `:diff <refA>` (1 аргумент) (`internal/git/diff.go`, `DiffRefs`):**  
   Когда `oldRef != ""` и `newRef == ""`, код выполняет `args = append(args, oldRef, newRef)`, передавая в `git diff` пустой строковый аргумент `""`, на котором git завершается с ошибкой (`ambiguous argument ''`).
2. **Два бага в side-by-side (`internal/core/diffview.go`):**
   - В `appendSideBySideRows` + `renderDiffRow` при спаривании `-` и `+` поле `row.kind` остаётся `diffRowRemoved`, из-за чего **правая колонка (добавленный текст)** рисуется красным стилем `th.GitDeleted` и с маркером `- `.
   - `appendSideBySideRows` спаривает только `-`→`+`, но `git.UnifiedDiff` при замене выдаёт **`+` раньше `-`**, поэтому для `:diff <fileA> <fileB>` и `:diffthis` замены вообще не склеиваются в одну строку.
3. **Гонка данных в серверном тесте (`internal/server/diff_test.go`, `waitDiffTitle`):**  
   Асинхронный `sess.run(func(c *core.Core) { title = c.Title() })` с немедленным чтением `title` без синхронизации. Кроме того, тест проверяет только `c.Title()`, но не проверяет, что diff-строки реально отрендерились.
4. **Самое слабое покрытие в `internal/core`:** всего 3 теста в `internal/core/diffview_test.go`. Нет тестов на `git.Repo.DiffRefs`, нет теста на конфликтное сравнение (dirty-буфер + изменённый диск), нет теста на `SetDiffError`, stale ID, пустой diff, `maxDiffBytes`, нет проверки `AllocsPerRun` для side-by-side и нет проверки цветов/содержимого side-by-side.
5. **Блокируется `<C-q> d` (detach)**, пока открыт diff-вид (`core.go` перехватывает все клавиши в `c.diffKey`).
6. **Недочёты UX/документации:** переключение `t` на `(no changes)` стирает строку `(no changes)`; `internal/core/help.go` **не обновлён вообще**; в `docs/tasks/16-general-diff-view.md` одна общая строка в Progress Log.

### Что поправить перед merge (C)
1. Исправить `git.DiffRefs`: не добавлять пустые `oldRef`/`newRef` в `args`, добавить `TestDiffRefs` (0/1/2 аргумента).
2. Исправить `appendSideBySideRows` и `renderDiffRow`: разделить стили левой и правой колонок и спаривать изменения независимо от порядка `+`/`-`.
3. Исправить `waitDiffTitle` на `sess.call(...)` и проверять отрендеренные строки.
4. Расширить `internal/core/diffview_test.go` (конфликт, ошибки, stale ID, пустой diff, side-by-side allocs и содержимое).
5. Поддержать `<C-q> d` в `diffKey`, сохранить `(no changes)` при переключении `t` и обновить `internal/core/help.go`.

---

## Итоговый выбор для PR

**Рекомендую принять за основу Кандидата A (7.7 / 10.0).**  
Причины с точки зрения ревьюера PR и сопровождения:
- **Доверие к тестам:** это единственный дифф с чистыми, не-гоночными E2E-тестами (`sess.call`) и широким покрытием core-логики, включая zero-alloc в обоих режимах.
- **Качество UX:** реальный paired side-by-side, сохранён `<C-q> d`, заполнены и `quickHelp`, и основной `help.go`, точные `docs/ARCHITECTURE.md` и `docs/git.md`.
- **Минимальный объём правок до merge:** устранить баг с `s.git == nil` в `session.go`, добавить лимит размера файла, отфильтровать `\ No newline`, сливать пересекающиеся ханки и убрать мёртвые `oldLine`/`newLine`/`hunkPrefix`.

*(Примечание: архитектурную идею C — вынос `git.UnifiedDiff`/`DiffTexts` и `maxDiffBytes` + `IsRegular()` — имеет смысл учесть при доводке A или отдельной задачей.)*
