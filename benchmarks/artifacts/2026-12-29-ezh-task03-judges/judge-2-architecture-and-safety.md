# Отчёт независимого слепого судьи №2 — `03-structure-breadcrumbs`

Фокус оценки: архитектурная чистота и минимальность диффа, регрессии и безопасность (core-горутина, устаревшие версии буфера, nil-deref, перехват `Space`/клавиш, существующие тесты), hot-path производительность и zero-alloc рендер.

---

## 1. Таблица оценок (10-балльная шкала)

| Критерий | Макс. | A | B | C |
| :--- | :---: | :---: | :---: | :---: |
| **ТЗ и полнота** | 4.0 | 3.0 | 2.9 | 3.4 |
| **Регрессии и безопасность** | 2.0 | 1.3 | 1.2 | 1.4 |
| **Архитектура и минимальность** | 2.0 | 1.3 | 1.7 | 1.5 |
| **Тесты и документация** | 2.0 | 1.6 | 1.3 | 1.8 |
| **Итого** | **10.0** | **7.2** | **7.1** | **8.1** |

**Итоговое ранжирование:** **1. C (8.1)** → **2. A (7.2)** → **3. B (7.1)**.

---

## 2. Архитектурный и технический разбор

### Кандидат C — 1 место (8.1 / 10)
- **LSP и данные:** единственный кандидат, который корректно сохраняет **оба** диапазона LSP — `Range` (весь блок объявления для follow-cursor) и `SelRange` (позиция имени для прыжка) через `lsp.SymbolNode` / `parseSymbolTree` (`internal/lsp/requests.go`). Конвертация UTF-16→rune колонок выполняется на стороне сервера через `positionLineCol` (`internal/server/lsp.go`), вне core-горутины, без копирования всего текста буфера в `LSPRequest.Text`.
- **Минимальность / дублирование:** `parseSymbolTree` и `LSPDocumentStructure` частично дублируют существующие `parseSymbols` / `LSPDocumentSymbols`, но это оправдано отсутствием раздельных `Range`/`SelRange` в `lsp.Symbol`. Размер диффа — самый большой (1995 строк).
- **Клавиатура и безопасность:** единственный кандидат, который **не ломает ввод пробела** при фильтрации `/` (`!c.structure.filtering` в `internal/core/core.go`). `trackStructureCursor()` проверяет `st.path == c.doc.Path`, а `documentSwitched()` сразу сбрасывает `crumbs`. UTF-8-безопасный `<BS>` (`[]rune`). `flattenStructure` корректно переиндексирует `c.structure.nodes[idx]` после рекурсивного вызова (без dangling-указателя при реаллокации слайса).
- **Zero-alloc render:** `renderStructureTile` и `renderBreadcrumbs` работают строго по предвычисленным строкам (`r.label`, `c.crumbText`, `c.structure.status`), покрыты `TestStructureRenderDoesNotAllocate`.
- **Тесты и документация:** единственное решение с тестами на **всех трёх уровнях**: core (`internal/core/structure_ui_test.go`), парсер LSP (`internal/lsp/structure_test.go`) и E2E с фейковым LSP поверх сокета (`TestLSPStructureFlow` в `internal/server/lsp_test.go`). Хелпер `toolStripYFor` в `toolstrip_test.go` устраняет хрупкие индексы.

### Кандидат A — 2 место (7.2 / 10)
- **LSP и данные:** добавляет `LSPStructureSymbols` и `OutlineSymbol` поверх существующего `s.lsp.DocumentSymbols`, **но не меняет `parseSymbols`**. Поскольку `parseSymbols` предпочитает `SelectionRange` вместо `Range`, у реальных LSP (например, `gopls`) `EndLine` окажется строкой идентификатора, а не концом тела функции/структуры.
- **Состояние дерева:** единственный кандидат, сохраняющий состояние свёртки (`collapsed map[string]bool`) между обновлениями символов.
- **Breadcrumbs и навигация:** клик по символу переходит к объявлению, клик по имени файла корректно вызывает `c.documentSymbols()` (пикер символов по ТЗ). `breadcrumbRows()` отключает полосу при сплитах (`c.splitValid()`).
- **Zero-alloc render:** `nameW` и `tagW` предвычислены, `Render` без аллокаций (покрыто `TestStructureRenderDoesNotAllocate`). Однако `rebuildStructureRows` на каждом ключе фильтра/свёртки аллоцирует `fmt.Sprintf` внутри `structureNodeVisible` в цикле по предкам.
- **Тесты и документация:** есть `internal/config/config_test.go` (`TestBreadcrumbsAndStructureTile`), `toolStripRowOf` в `toolstrip_test.go`, пункты в `palette.go`, но нет `lsp` и `server` E2E-тестов.

### Кандидат B — 3 место (7.1 / 10)
- **Архитектура и минимальность (лучший в этой категории):** минимальный дифф (1624 строки). Переиспользует существующий `LSPDocumentSymbols` (один флаг `Structure bool`), расширяет `lsp.Symbol` полем `Depth int` в существующем `parseSymbols`, переиспользует `s.symbolChoices` (UTF-16 конвертация работает бесплатно) и не копирует текст буфера. Вынес единый хелпер `textTop()` во все 8 мест расчёта координат (`core.go`, `render.go`, `mouse.go`, `lsp.go`, `markdown.go`, `test_ui.go`).
- **Оценка курсора:** из-за отсутствия `EndLine` в `lsp.Symbol` использует эвристику `n.line <= line` (выбор последнего начавшегося узла). В отличие от A, она не «умирает» внутри тел функций, но может ошибочно считать активным уже закрывшийся символ.
- **Zero-alloc render:** предвычисленные `r.label` и без-аллокационный `itoa` для статуса; `Render` не аллоцирует (`TestStructureRenderDoesNotAllocate`), хотя `renderBreadcrumbs` мутирует `st.crumbHits`/`st.crumbNodes` прямо во время отрисовки (грязнее по чистоте, но 0 alloc после прогрева).
- **Тесты и документация:** нет `config_test.go`, нет `server` E2E-теста, нет записей в `palette.go`, не обновлён `docs/tasks/README.md`, в `agent_tabs_test.go` и `toolstrip_test.go` индексы иконок просто сдвинуты вручную (`[6]`, `[4]`).

---

## 3. Найденные регрессии, баги и риски

### Критические / заметные баги

1. **[C] Повреждение UTF-8 среза и дрейф hit-боксов в breadcrumbs** (`internal/core/structure_ui.go`, `rebuildCrumbs` / `renderBreadcrumbs`):
   - `x += len(crumbSep)` добавляет **5 байт** вместо 3 display-ячеек (`" › "` — 5 байт в UTF-8). Из-за этого клики в `crumbHits` сдвигаются на +2 ячейки за каждый разделитель, а расчёт усечения завышает ширину.
   - `c.crumbLastStart = start` хранит смешанное смещение (байты для `crumbSep`, руны `utf8.RuneCountInString(seg.text)` для имён, `2` вместо `4` байт для `"… "`). Затем `c.crumbText[:c.crumbLastStart]` режет строку по неверному байтовому индексу — на любом многобайтном UTF-8 имени/пути или при усечении будет сдвинута подсветка или разрезана руна.
   - Тест `TestBreadcrumbsToggleJumpAndRender` вызывает `c.breadcrumbClick` напрямую, а не через `c.Mouse(...)`, поэтому баг не пойман.

2. **[B] Утечка символов предыдущего файла в breadcrumbs** (`internal/core/structure.go`, `structureActive`):
   - Нет проверки `st.path == c.doc.Path`. При переключении с файла с LSP-символами на файл без LSP (или другой файл до ответа сервера) `renderBreadcrumbs()` покажет `README.md › main › Helper › Run` — чужое дерево символов.

3. **[A] Нерабочий follow-cursor внутри тел символов на реальном LSP** (`internal/server/lsp.go`, `case core.LSPStructureSymbols` + `internal/core/structure.go`, `trackStructure`):
   - `EndLine` берётся из `sym.Range.End.Line` функции `parseSymbols`, которая предпочитает `selectionRange` (только имя символа) вместо `range`. Для реального `gopls` условие `sym.Line <= line && line <= sym.EndLine` сработает только на самой строке объявления. В `structure_test.go` это замаскировано фейковыми `EndLine` на весь блок.

4. **[A, B] Перехват `Space` при активном фильтре `/`** (`internal/core/core.go`, `Key()`):
   - `case panelProject, ..., panelStructure:` срабатывает безусловно без проверки `!c.structure.filtering`. Нажатие пробела при вводе фильтра запускает `c.tileLeader` вместо ввода символа.

5. **[C] Пропущены `+ c.breadcrumbRows()` в попапах LSP** (`internal/core/lsp.go`, `completionRect` и `renderSignature`):
   - При включённых breadcrumbs попапы автодополнения и сигнатур рисуются на 1 строку выше (перекрывают строку курсора).

### Прочие дефекты и замечания

- **[A]** `requestStructure()` (`internal/core/structure.go`) копирует весь буфер в `Text: s.String()` при каждом сохранении/переключении вкладки, хотя `server/lsp.go` это поле вообще не читает.
- **[A]** `structureJump()` (`internal/core/structure.go`) передаёт сырые UTF-16 координаты `sym.Line+1, sym.Col+1` без конвертации в rune-колонки (`positionLineCol`).
- **[A]** `structureKey()` (`internal/core/structure.go`) в `<BS>` режет `st.filter` по байтам (`st.filter[:len(st.filter)-1]`), что ломает UTF-8 при удалении не-ASCII символов.
- **[A]** `rebuildCrumbs()` при нехватке ширины удаляет `st.crumbs[0]` — имя файла.
- **[A]** `rebuildStructureTree()` строит дерево сравнением строковых имён `sym.Container` (хрупко при shadowing).
- **[A]** `editorMouse` (`internal/core/mouse.go`) не добавляет `+ c.breadcrumbRows()` к порогу drag-скролла.
- **[A]** `breadcrumbRows()` не учитывает `c.markdownPreview` (хотя клик в `markdown.go` смещён).
- **[B]** `structureBuild()` затирает `collapsed` состояние всех узлов на каждом обновлении.
- **[B]** `renderBreadcrumbs()` не усекает длинный путь по ширине панели; клик по имени файла (`h.node == -1`) в `structureCrumbClick()` возвращает `false` и ничего не открывает.
- **[B]** `ApplyLayout()` вызывает `showStructurePanel(false)` без `requestStructure()`.
- **[B]** `structureKindTag()` схлопывает методы и функции в `"fn"`, а поля и переменные в `"va"`.
- **[C]** В `structureLabel()` (`internal/core/structure_ui.go`) отсутствуют маркеры `▸`/`▾` для свёрнутых/развёрнутых контейнеров.
- **[C]** `ShowStructure()` затирает `collapsed` состояние на каждом обновлении символов.
- **[C]** `breadcrumbRows()` проверяет `!c.markdownPreview`, но не проверяет `c.splitValid()`.
- **[C]** Клик по имени файла в breadcrumbs открывает тайл `Structure` вместо пикера символов (допустимое упрощение, но отличается от A).

---

## 4. Рекомендация

Лучшая база для принятия — **C (8.1)** при условии обязательного исправления трёх точечных багов:
1. Заменить `len(crumbSep)` и смешанный `crumbLastStart` в `rebuildCrumbs()` на раздельный подсчёт display-ячеек и байтового индекса (плюс тест через `c.Mouse`).
2. Добавить `c.breadcrumbRows()` в `completionRect()` и `renderSignature()` (лучше по образцу хелпера `textTop()` из **B**).
3. Добавить маркеры `▸`/`▾` в `structureLabel()` и сохранение `collapsed` по ключу узла при обновлении символов (как в **A**).
