# Отчёт независимого слепого судьи №1 (полнота ТЗ, UX и крайние случаи)

Задача: `03-structure-breadcrumbs`  
Изученные артефакты: `task-spec.md`, `diff-A.patch`, `diff-B.patch`, `diff-C.patch` (папка `2026-12-29-ezh-task03-judges/`).

## 1. Таблица оценок (0..10.0)

| Кандидат | ТЗ и полнота (0..4.0) | Регрессии и безопасность (0..2.0) | Архитектура и минимальность (0..2.0) | Тесты и документация (0..2.0) | Итого (0..10.0) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A** | **3.4** | **1.5** | **1.7** | **1.6** | **8.2** |
| **C** | **3.2** | **1.0** | **1.5** | **1.9** | **7.6** |
| **B** | **2.8** | **1.2** | **1.8** | **1.5** | **7.3** |

---

## 2. Чеклист по пунктам ТЗ (`task-spec.md`)

| Пункт ТЗ | A | B | C |
| :--- | :---: | :---: | :---: |
| `panelStructure`, `:tile structure [left\|right\|top\|bottom]` | ✅ (`structure`/`outline`) | ✅ (`structure`/`outline`) | ✅ (`structure`/`outline`, `:structure`) |
| `[editor.tiles] structure` (дефолт `left`) + валидация | ✅ | ✅ | ✅ |
| Иконка в левом tool strip (`Space 2`, `toolstrip.go`) | ✅ `≣` | ✅ `⊞` | ✅ `⧉` |
| Переиспользование `parseSymbols` / иерархии LSP | ⚠️ свой `LSPStructureSymbols` + стек по `Container` (хрупко при дублях имён) | ✅ добавляет `Depth` прямо в `parseSymbols` | ⚠️ дублирует парсинг (`DocumentSymbolsTree` / `parseSymbolTree`) |
| Tree-sitter fallback (опционально) | — (пропущено) | — (пропущено) | — (пропущено) |
| Expand/collapse контейнеров | ✅ `l`/`Tab`/`h` + клик по левым колонкам; **нет `<Left>`/`<Right>`** | ✅ `h`/`l`/`<Left>`/`<Right>`/`<Tab>` + клик по маркеру; `▸`/`▾` есть | ⚠️ `h`/`l`/`<Left>`/`<Right>`/`<Tab>` + клик по kind-тегу, **но в `structureLabel` нет индикатора `▸`/`▾`** |
| Сохранение состояния сворачивания при обновлении | ✅ (`collapsed map[string]bool` по `name\x00line:col`) | ❌ сбрасывается при `structureBuild` | ❌ сбрасывается при `ShowStructure` |
| Фильтр/поиск внутри outline (`/`) | ⚠️ работает (с предками), **но текст фильтра нигде не рисуется**; только ASCII; есть `<C-h>` | ✅ работает (с предками), статус `FILTER · ...`, Unicode; **но `Space` перехватывается `tileLeader`** | ✅ работает (с предками), статус `STRUCTURE /...`, Unicode; нет `<C-h>`, принимает одиночные control-символы |
| `Enter` / клик → переход к символу | ✅ фокус остаётся в тайле | ✅ фокус возвращается в редактор | ✅ фокус возвращается в редактор |
| Отслеживание курсора (follow-cursor) | ✅ по диапазону `Line..EndLine` с обратным проходом | ❌ только `n.line <= line` (без `EndLine`) и **без проверки `st.path == c.doc.Path`** | ✅ по диапазону `startLine..endLine` + `scrollStructureToActive` |
| Kind-теги/иконки | ✅ (`fn`, `m`, `type`, `const`, `field`, `var`) | ✅ (`ty`, `fn`, `cn`, `va`, `·`) | ✅ (`sr`, `fd`, `mn`, `fn`, `cl`, `if`, `en`, `cn`, `vr`, ...) |
| Breadcrumbs (`[editor] breadcrumbs`, `:set breadcrumbs\|nobreadcrumbs`) | ✅ | ✅ | ✅ |
| Клик по сегментам breadcrumbs (символ / файл) | ✅ символ → jump; файл → symbol picker (`documentSymbols`) | ⚠️ символ → jump; файл → **ничего не делает** | ✅ символ → jump; файл → открывает тайл `Structure` |
| Усечение breadcrumbs на узком экране | ✅ отбрасывает ведущие сегменты по `ui.TextWidth` | ❌ не усекает (обрезается краем экрана) | ⚠️ усекает ведущие символы, **но путает байты и ячейки (`len(crumbSep)` = 5 вместо 3)** |
| Обновление через `lsp.bgReqs` + отброс устаревших версий | ✅ `queueBackgroundLSP` + проверка `path`/`version` | ✅ `queueBackgroundLSP` + проверка `path`/`version` | ✅ `queueBackgroundLSP` + проверка `path`/`version` |
| Zero-alloc `render` (тест) | ✅ | ✅ | ✅ |
| Сохранение в раскладке (`Layout`/`ApplyLayout`) | ✅ | ✅ (не крадёт фокус: `showStructurePanel(false)`) | ✅ (крадёт фокус: `openStructure()`) |
| Сдвиг попапов completion/signature на высоту breadcrumbs | ✅ | ✅ (через `c.textTop()`) | ❌ **забыто** — попапы перекрывают строку курсора/breadcrumbs |
| Сплиты и markdown preview при breadcrumbs | ✅ отключены в сплитах (`!c.splitValid()`); в preview сдвиг клика учтён | ⚠️ не отключены ни в сплитах, ни в preview (сдвиг клика учтён) | ⚠️ отключены в preview (`!c.markdownPreview`), но не в сплитах |
| Обновление `docs/ARCHITECTURE.md` и `docs/ide.md` | ✅ (+ `AGENTS.md`, `palette.go`, tasks) | ✅ (+ `quickHelp`, `:set` usage) | ✅ (+ `AGENTS.md`, `palette.go`, tasks, `:set` usage) |
| Тесты (flattening, cursor tracking, render, server/config) | ✅ core + config + toolstrip/shortcuts (нет server E2E) | ✅ core + lsp depth + shortcuts (нет config и server E2E) | ✅ core + lsp tree + **server E2E (`TestLSPStructureFlow`)** |

---

## 3. Ключевые находки по кандидатам

### Кандидат **A** (`8.2 / 10.0`)
**Сильные стороны:**
- Самая продуманная обработка крайних случаев UX: отслеживание курсора по `Line..EndLine`, сохранение свёрнутых узлов в `collapsed` при обновлении символов, отключение breadcrumbs в сплитах (`!c.splitValid()`), корректное усечение сегментов по `ui.TextWidth`, клик по имени файла открывает `documentSymbols`, ручное обновление `r`, сдвиг попапов completion/signature.
- Чистая работа с `c.structure.anc`/`stack`/`matched` без аллокаций в `render`.
- Нет конфликта `Space` в режиме фильтра.

**Проблемы и недочёты:**
- **Баг UTF-16 (`internal/server/lsp.go`):** передаёт сырые `sym.Range.Start.Character` (UTF-16, 0-based) без конвертации через `positionLineCol`, и `structureJump` делает `c.RevealPath(sym.Path, sym.Line+1, sym.Col+1)`. На строках с табами или не-ASCII символами переход промахнётся по колонке.
- **Критичный UX-пробел с фильтром:** в `renderStructureTile` и в статусе тайла нигде не отображается введённая строка фильтра (`st.filter`), а ввод принимает только 1-байтовый ASCII (нет кириллицы/Unicode).
- **Узкий тайл:** правый `tag` (`x+w-1-r.tagW`) может перекрывать имя символа — нет проверки пересечения с `cx`.
- **Построение дерева:** восстанавливает иерархию по совпадению имени `sym.Container` в стеке вместо использования явной иерархии `parseSymbols` (`Depth`/`Children`).
- **Навигация/доки:** нет `<Left>`/`<Right>`, `g`/`G`; не обновлены `quickHelp` (`F1`) и строка `usage:` у `:set`; нет E2E-теста `internal/server`.

### Кандидат **C** (`7.6 / 10.0`)
**Сильные стороны:**
- Лучшее тестовое покрытие среди всех троих: юнит-тесты в `internal/core/structure_ui_test.go`, `internal/lsp/structure_test.go` и полноценный E2E-тест `TestLSPStructureFlow` с фейковым LSP-сервером в `internal/server/lsp_test.go`.
- Настоящее дерево `SymbolNode.Children`, корректная конвертация UTF-16 через `positionLineCol`, точный follow-cursor по `startLine..endLine` с автопрокруткой, корректный гард `!c.structure.filtering` для `Space` (`tileLeader`), пропуск breadcrumbs в markdown preview, сохранение `selNode` при перестроении строк.
- Обновлены `AGENTS.md`, `palette.go`, `help.go`, `:set` usage и вся документация.

**Проблемы и недочёты:**
- **Серьёзный баг отрисовки breadcrumbs (байты vs ячейки):** в `renderBreadcrumbs` строка режется как `c.crumbText[:c.crumbLastStart]` и `c.crumbText[c.crumbLastStart:]`, где `crumbLastStart` — это **номер колонки (в рунах)**, а не байтовый индекс! Поскольку разделитель `" › "` занимает 5 байт (3 ячейки), а `"… "` — 4 байта (2 ячейки), срез попадает в середину строки/символа и ломает отображение и подсветку последнего сегмента.
- **Баг клика по breadcrumbs:** в `rebuildCrumbs` используется `len(crumbSep)` (5 байт) вместо экранной ширины (3 ячейки), из-за чего хит-зоны `crumbHits` сдвигаются на +2 ячейки на каждый разделитель.
- **Регрессия попапов:** `completionRect()` и `renderSignature()` не сдвинуты на `c.breadcrumbRows()` — при включённых breadcrumbs окна перекрывают строку курсора/панель breadcrumbs.
- **UX-пробел в дереве:** в `structureLabel` нет визуального маркера `▸`/`▾` — невозможно отличить свёрнутый/развёрнутый контейнер от листа.
- **Прочее:** `ApplyLayout` вызывает `openStructure()` и забирает фокус; при обновлении символов сбрасывается состояние `collapsed`; фильтр принимает одиночные управляющие символы.

### Кандидат **B** (`7.3 / 10.0`)
**Сильные стороны:**
- Самый минимальный и архитектурно точный патч по духу ТЗ: добавляет только `Depth int` в `lsp.Symbol` / `parseSymbols` и флаг `Structure bool` в `LSPRequest`, переиспользуя `LSPDocumentSymbols` и `s.symbolChoices` (UTF-16 конверсия работает из коробки).
- Удобный хелпер `c.textTop()`, применённый и в `completionRect`/`renderSignature`.
- Видимый статус `FILTER · <text>`, поддержка Unicode в фильтре, `g`/`G`/`<Left>`/`<Right>`/`<Tab>`/`q`, сохранение фокуса в редакторе при `ApplyLayout` (`showStructurePanel(false)`).
- Обновлены `quickHelp`, полное описание в `help.go` и `usage:` у `:set`.

**Проблемы и недочёты:**
- **Критичный баг переключения вкладок (утечка символов в breadcrumbs):** `structureActive()` проверяет `st.hasData`, но **не проверяет `st.path == c.doc.Path`**. При переключении с Go-файла на файл без LSP breadcrumbs продолжают показывать символы старого файла.
- **Слабый follow-cursor:** `structureActive()` не использует `EndLine` (только `n.line <= line`). На пустых строках между функциями подсвечивается предыдущая функция, а внутри `struct` после поля — само поле вместо структуры.
- **Конфликт шортката в фильтре:** `panelStructure` включён в `tileLeader` для `Space` **без проверки `!c.structure.filtering`** — пробел внутри фильтра срабатывает как лидер переключения тайлов.
- **Пробелы UX breadcrumbs:** нет усечения длинной строки на узком экране, клик по сегменту файла игнорируется (`h.node >= 0`), breadcrumbs не отключаются в сплитах.
- **Прочее:** состояние `collapsed` сбрасывается при обновлении, нет команды `r` для ручного обновления, не обновлён `palette.go` (Find Action), нет тестов в `internal/config` и `internal/server`.

---

## 4. Общее замечание по `editorMouse` (все три кандидата)

Во всех трёх патчах (`A`, `B`, `C`) в `internal/core/mouse.go` клик по строке breadcrumbs передаёт координату `m.X - c.editorX()`, тогда как `renderBreadcrumbs` рисует полосу от левого края `Grid` (`x = 0` в B/C, `x = 1` в A). Если `c.editorX()` ненулевой (gutter / номера строк), клики по сегментам будут смещены на ширину gutter.

---

## 5. Итоговое ранжирование и обоснование

1. **A (8.2 / 10.0)** — лучший баланс полноты ТЗ, качества UX и отсутствия ломающих визуальных багов: единственная реализация с рабочим `EndLine`-трекингом, сохранением `collapsed` между обновлениями, корректными breadcrumbs (сплиты, усечение, symbol picker на файле) и сдвинутыми попапами. Требуются лишь точечные правки (UTF-16 колонка при переходе, показ строки фильтра, ограничение ширины `tag`).
2. **C (7.6 / 10.0)** — сильное инженерное решение с лучшими тестами (включая E2E с фейковым LSP) и чистым деревом `SymbolNode`, но три конкретных UX/render-бага (`crumbLastStart` как байт vs ячейка, `len(crumbSep)` в хит-тестах, отсутствие `▸`/`▾` и несдвинутые попапы) заметно снижают балл за регрессии и UX.
3. **B (7.3 / 10.0)** — самый аккуратный и компактный diff с правильным переиспользованием `parseSymbols`, но из-за утечки символов в breadcrumbs при смене файла, отсутствия `EndLine`-трекинга, перехвата `Space` в фильтре и отсутствия усечения breadcrumbs требует наибольшей доработки по UX и крайним случаям.
