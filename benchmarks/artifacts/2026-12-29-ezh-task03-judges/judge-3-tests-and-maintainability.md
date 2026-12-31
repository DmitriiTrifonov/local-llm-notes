# Отчёт независимого слепого судьи №3 (тесты, читаемость, поддерживаемость, готовность к PR)

Задача: `03-structure-breadcrumbs`  
Изучены только анонимные артефакты: `task-spec.md`, `diff-A.patch`, `diff-B.patch`, `diff-C.patch`.

## Сводная таблица оценок

| Критерий | Макс. | **A** | **B** | **C** |
| :--- | :---: | :---: | :---: | :---: |
| **ТЗ и полнота** | `4.0` | **3.2** | **2.8** | **3.0** |
| **Регрессии и безопасность** | `2.0` | **1.5** | **1.4** | **1.2** |
| **Архитектура и минимальность** | `2.0` | **1.6** | **1.7** | **1.4** |
| **Тесты и документация** | `2.0` | **1.7** | **1.4** | **1.6** |
| **Итого** | `10.0` | **8.0** | **7.3** | **7.2** |

---

## Детальный разбор кандидатов

### Кандидат A — 8.0 / 10.0 (1-е место, наиболее готов к PR)

**Тесты и покрытие:**
- Лучший набор unit-тестов среди всех кандидатов:
  - `internal/core/structure_test.go` (12 тестов): `TestStructureFlattensTreeAndJumps`, `TestStructureCollapseExpandAndParent`, `TestStructureFilter`, `TestStructureCursorTrackingAndCrumbs`, `TestStructureStaleResponseDropped`, `TestStructureRenderDoesNotAllocate` (`testing.AllocsPerRun(50, ...)` сразу с тайлом, breadcrumbs и tool strip), `TestStructureLayoutPersistence` (включая `Sides` и `ApplyLayout`), `TestStructureDefaultSideFromConfig`, `TestStructureTileCommandMovesSide`, `TestBreadcrumbsToggleAndRefresh`, `TestBreadcrumbsClickJumpsAndOpensPicker`, `TestStructureTileMouseJumpAndToggle`.
  - `internal/config/config_test.go`: единственная проверка конфига (`TestBreadcrumbsAndStructureTile`: дефолты, парсинг TOML, сохранение соседних дефолтов, ошибка валидации невалидной стороны).
  - В `toolstrip_test.go` добавлен хелпер `toolStripRowOf(name)` (и переиспользован в `agent_tabs_test.go`), так что тесты не ломаются при изменении порядка иконок.
  - Проверяется, что запрос действительно уходит в фоновую LSP-очередь (`takeLSPRequestOf`).
- **Пробел:** нет E2E-теста с фейковым LSP-сервером в `internal/server/lsp_test.go`.

**Читаемость и поддерживаемость:**
- Всё состояние и логика чисто инкапсулированы в `internal/core/structure.go` и `structureState`.
- Не трогает `internal/lsp` — минимальная поверхность изменений между пакетами.
- O(N) восходящий проход при фильтрации дерева; прекомпьют `nameW`/`tagW` оставляет `renderStructureTile` и `renderBreadcrumbs` максимально простыми и zero-alloc.
- Аккуратно обновлены смещения для `completionRect`, `renderSignature`, `markdownPreviewClick`, `hit`, `testCaseAt`.
- Документация (`AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/ide.md`, `docs/tasks/03-structure-breadcrumbs.md`, `docs/tasks/README.md`) полная и точная.

**Замечания / дефекты:**
1. В `structureKey` удаление при фильтрации (`<BS>`) режет строку по байтам (`st.filter[:len(st.filter)-1]`), а ввод ограничен ASCII (`len(key) == 1 && key[0] >= 0x20 && key[0] != 0x7f`).
2. `requestStructure()` передаёт `Text: s.String()`, хотя сервер (`internal/server/lsp.go`) для `LSPStructureSymbols` его вообще не использует — лишняя аллокация/копия всего буфера при каждом сохранении и переключении вкладок.
3. Дерево восстанавливается по имени `Container` (`st.symbols[top.sym].Name == sym.Container`), что хрупко при совпадении имён символов.
4. `OutlineSymbol` хранит 0-based UTF-16 `Line`/`Col`, но `structureJump` делает `c.RevealPath(sym.Path, sym.Line+1, sym.Col+1)` без конвертации UTF-16.
5. В `core.go` при фокусе на `panelStructure` не проверяется `!c.structure.filtering` перед активацией `tileLeader` на пробел.
6. В `rebuildCrumbs` при усечении узкой строки сбрасывается `st.crumbs[0]` (имя файла), а не промежуточные сегменты.

---

### Кандидат B — 7.3 / 10.0 (2-е место, самая чистая/минимальная архитектура)

**Тесты и покрытие:**
- `internal/core/structure_test.go` (9 тестов): покрытие открытия/листинга, jump/collapse (`q`, `Space 2`), фильтра (включая проверку `FILTER` в статусе), stale drops по пути и версии, `structureActive`, рендера/тоггла/клика breadcrumbs, `TestStructureToolStripIcon`, `TestStructureRenderDoesNotAllocate` (`testing.AllocsPerRun(50, ...)`), `TestStructureLayoutPersists`.
- `internal/lsp/lsp_test.go`: добавлена проверка `syms[0].Depth`/`syms[1].Depth` в существующий `TestClientFakeServer`.
- **Пробелы:**
  - Нет теста на клик/скролл мышью внутри тайла `Structure` (`structureTileMouse`).
  - Нет теста в `internal/config/config_test.go`.
  - Нет E2E-теста в `internal/server/lsp_test.go`.
  - Нет проверки, что запрос уходит в фоновую LSP-очередь (`lsp.bgReqs`).
  - В `toolstrip_test.go` и `agent_tabs_test.go` индексы обновлены хардкодом (`[3]`→`[4]`, `[5]`→`[6]`) — хрупко при будущих правках tool strip.

**Читаемость и поддерживаемость:**
- **Самый компактный и минималистичный дифф:** всего `Depth int` (`json:"-"`) в `lsp.Symbol` и флаг `req.Structure bool` в `LSPRequest`, без дублирования типов и парсеров.
- Отличный хелпер `Core.textTop()` (`c.tabRows() + c.breadcrumbRows()`), уменьшающий риск рассинхрона координат в `textRows`, `hit`, `completionRect`, `renderSignature`, `markdownPreviewClick`, `testCaseAt`.
- Unicode-безопасный фильтр (`[]rune` при `<BS>` и вводе).
- Zero-alloc render за счёт предвычисленных `label` и `status`.
- **Минусы:** собственная реализация `itoa()` вместо `strconv.Itoa`; не добавлены пункты в `palette.go` (Find Action); не обновлён `AGENTS.md`.

**Замечания / дефекты:**
1. Нет `EndLine` у `SymbolChoice`, поэтому `structureActive()` берёт ближайший символ выше курсора — вне тела функции (например, на пустых строках или в конце файла) подсвечивается неверный символ.
2. Клик по имени файла в breadcrumbs ничего не делает (`h.node >= 0` отсекает `node == -1`).
3. `crumbHits` включает разделитель `" › "`, поэтому клик по разделителю прыгает к следующему символу.
4. Как и у A, при фильтрации нажатие пробела перехватывается `tileLeader` в `core.go`.

---

### Кандидат C — 7.2 / 10.0 (3-е место, единственный с E2E-тестом, но больше всего багов и шума)

**Тесты и покрытие:**
- **Сильная сторона:** единственный кандидат с полноценным E2E-тестом `TestLSPStructureFlow` в `internal/server/lsp_test.go` (запускает фейковый LSP-сервер по stdio, проверяет `:tile structure` → `fakeFunc` и `:set breadcrumbs` → `›`) и отдельным `internal/lsp/structure_test.go` (`TestParseSymbolTree`: вложенность, fallback `range`→`selectionRange`, `null`/битый JSON).
- `toolStripYFor(t, c, name)` — аккуратный хелпер для `toolstrip_test.go` и `agent_tabs_test.go`.
- `internal/core/structure_ui_test.go` (7 тестов): листинг, fold/filter/jump, курсор, stale drops, breadcrumbs, `AllocsPerRun(50)`, layout persistence.
- **Пробелы и слабые места тестов:**
  - `TestBreadcrumbsToggleJumpAndRender` вызывает `c.breadcrumbClick(...)` напрямую в обход `c.Mouse(...)` (поэтому тест не поймал баг смещения хитбоксов).
  - Пришлось делать `c.Resize(200, 24)` из-за того, что в breadcrumbs используется полный путь `c.doc.Name` вместо короткого имени.
  - Нет тестов на мышь внутри тайла `Structure`, нет `config_test.go`, нет проверки `Sides` при восстановлении раскладки.
  - **Шум в диффе:** добавлен отладочный `lastFrames` и `t.Logf` в не относящийся к задаче `TestLSPCompletionFlow`.

**Читаемость и поддерживаемость:**
- **Хорошо:** единственный кандидат, который правильно закрыл пробел в `core.go` (`!c.structure.filtering` для `Space` `tileLeader`) и единственный, кто конвертирует UTF-16 колонки через `positionLineCol`.
- **Хуже остальных:**
  - Самая большая новая поверхность API в `internal/lsp` и `internal/server` (`SymbolNode`, `DocumentSymbolsTree`, `parseSymbolTree`, `LSPDocumentStructure`, `structureNodes`, `structureNodesAt`).
  - 6 полей breadcrumbs (`crumbText`, `crumbLastStart`, `crumbHits`, `crumbChain`, `crumbSegs`, `crumbBuf`) вынесены прямо в `Core` вместо `structureState`.
  - Двухпроходная рекурсивная `flattenStructure` неочевидна и завязана на смежные индексы, возвращаемые рекурсией.
  - `rebuildStructureRows` вызывает рекурсивное замыкание `subtreeMatches` внутри `visit` — O(N²) при фильтрации глубоких деревьев.

**Замечания / дефекты:**
1. **Баг в `rebuildCrumbs()`:** используется `len(crumbSep)` (5 байт, т.к. `›` занимает 3 байта в UTF-8) вместо ширины в рунах/ячейках (3) — хитбоксы `crumbHits` сдвигаются на +2 ячейки за каждый разделитель.
2. **Пропущен `case structurePanelID` в `reopenCollapsed()`** (`internal/core/terminal.go`) — клик по свёрнутому чипу в статус-баре не откроет тайл обратно.
3. **Не обновлены смещения `completionRect()` и `renderSignature()`** — при включённых breadcrumbs попапы completion/signature смещены на 1 строку.
4. В фильтре `default: if utf8.RuneCountInString(key) == 1` допускает управляющие символы (`\x00`..`\x1f`, `\x7f`).
5. `structureNodes()` читает файл с диска (`os.ReadFile(path)`), что расходится с несохранённым буфером.

---

## Что нужно поправить перед merge (PR readiness)

- **Для A (рекомендуемый базовый PR, минимальный объём правок):**
  1. Убрать `Text: s.String()` из `requestStructure()` (убрать лишнюю аллокацию).
  2. Сделать `<BS>` и ввод в фильтре rune-безопасными + добавить `!c.structure.filtering` для `Space` `tileLeader` в `core.go`.
  3. Не выкидывать имя файла при усечении breadcrumbs в узкой панели.
  4. Добавить серверный E2E-тест в `internal/server/lsp_test.go` (по образцу C, но без правок в `TestLSPCompletionFlow`).
  5. Рассмотреть передачу `Depth` из `parseSymbols` (как у B) вместо склейки по имени `Container`.
  6. Конвертировать UTF-16 колонки при переходе к символу (или в server/lsp).

- **Для B (если важнее минимализм диффа):**
  1. Прокинуть `EndLine` (диапазон объявления) для точного `structureActive()`.
  2. Добавить `!c.structure.filtering` для `Space` `tileLeader` в `core.go`.
  3. Реализовать клик по сегменту файла в breadcrumbs и не включать `" › "` в `crumbHits`.
  4. Добавить пункты в `palette.go`, обновить `AGENTS.md`, заменить `itoa` на `strconv.Itoa`.
  5. Добавить тесты на мышь в тайле, `config_test.go`, `requestStructure()` и серверный E2E; заменить хардкодные индексы в `toolstrip_test.go`/`agent_tabs_test.go` на хелпер по имени.

- **Для C (наибольший объём правок до merge):**
  1. Исправить `len(crumbSep)` → `utf8.RuneCountInString(crumbSep)` / `ui.TextWidth(crumbSep)` в `rebuildCrumbs()`.
  2. Добавить `case structurePanelID` в `reopenCollapsed()`.
  3. Учесть `c.breadcrumbRows()` в `completionRect()` и `renderSignature()`.
  4. Убрать отладочный шум (`lastFrames`) из `TestLSPCompletionFlow`.
  5. Перенести поля `crumb*` внутрь `structureState`, отфильтровать управляющие символы в фильтре, использовать короткое имя файла в breadcrumbs и гонять тест клика breadcrumbs через `c.Mouse(...)`.

## Итоговое ранжирование

1. **A (8.0 / 10.0)** — лучший баланс качества тестов, инкапсуляции, читаемости и полноты; быстрее и безопаснее всего довести до merge.
2. **B (7.3 / 10.0)** — самый аккуратный и минимальный дифф (`Depth` + `textTop()`), но слабее по тестам и точности `structureActive()`.
3. **C (7.2 / 10.0)** — похвально за E2E-тест, `!filtering` и UTF-16, но заметно уступает по чистоте диффа и содержит регрессионные баги (`crumbSep`, `reopenCollapsed`, смещения попапов).
