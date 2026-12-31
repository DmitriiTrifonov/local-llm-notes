# Финальное решение PR Gatekeeper (`final-pr-decision.md`)

Задача: `03-structure-breadcrumbs`  
Роль: Мета-судья (PR Gatekeeper)  
Основание: перекрёстная сверка `judge-1-spec-and-ux.md`, `judge-2-architecture-and-safety.md`, `judge-3-tests-and-maintainability.md` и прямая проверка спорных мест по `diff-A.patch`, `diff-B.patch`, `diff-C.patch` и `task-spec.md`.

---

## 1. Сводная таблица оценок (среднее по 3 судьям)

| Кандидат | Судья 1 | Судья 2 | Судья 3 | ТЗ и полнота (4.0) | Регрессии и безопасность (2.0) | Архитектура и минимальность (2.0) | Тесты и документация (2.0) | Итого (10.0) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | **8.2** (#1) | 7.2 (#2) | **8.0** (#1) | **3.20** | **1.43** | 1.53 | 1.63 | **7.80** |
| **C** | 7.6 (#2) | **8.1** (#1) | 7.2 (#3) | **3.20** | 1.20 | 1.47 | **1.77** | **7.63** |
| **B** | 7.3 (#3) | 7.1 (#3) | 7.3 (#2) | 2.83 | 1.27 | **1.73** | 1.40 | **7.23** |

---

## 2. Разрешение фактических расхождений по тексту патчей

| Кандидат | Спорный пункт | Вердикт по патчу | Подтверждение |
| :--- | :--- | :--- | :--- |
| **A** | `EndLine` в `internal/server/lsp.go` приходит из `parseSymbols`, и что с `selectionRange` vs `range`? | **Подтверждено (прав Судья 2)** | `diff-A.patch` не изменяет `internal/lsp/` вовсе. В `internal/server/lsp.go` обработчик `case core.LSPStructureSymbols` вызывает `s.lsp.DocumentSymbols(ctx, req.Path)` и копирует `sym.Range.Start/End` напрямую в `OutlineSymbol.{Line,Col,EndLine,EndCol}`. Поскольку `parseSymbols` не обновлялся, реальный диапазон объявления (`range`) для `EndLine` не гарантируется, а колонка остаётся сырым UTF-16 без `positionLineCol`. |
| **A** | Конфликт `Space` при `filtering` в `internal/core/core.go` | **Подтверждено (правы Судьи 2 и 3; Судья 1 ошибся)** | `case panelProject, panelStructure, panelProblems, panelDebug, panelTest:` включает `c.tileLeader = true` **без** проверки `!c.structure.filtering`. |
| **A** | Строка фильтра `st.filter` нигде не рисуется | **Подтверждено (прав Судья 1)** | В `renderStructureTile` `st.filter` проверяется только как булево условие `if st.filter != ""` для текста `"No matches"` при пустом списке строк; сама строка фильтра не выводится ни в теле тайла, ни в `panel.status` (`" STRUCTURE "`). |
| **C** | `crumbSep` / `crumbLastStart` путает байты и ячейки | **Подтверждено (правы все 3 судьи)** | `const crumbSep = " › "` занимает **5 байт UTF-8** и **3 display-ячейки**. В `rebuildCrumbs()` используется `len(crumbSep)` (5) вместе с `utf8.RuneCountInString(seg.text)` (руны) и `x += 2` для `"… "` (4 байта). Затем `renderBreadcrumbs` одновременно режет байтовую строку `c.crumbText[:c.crumbLastStart]` и передаёт то же число как колонку сетки `g.Text(c.crumbLastStart, ...)`. Это ломает и хит-боксы `crumbHits`, и отрисовку/подсветку последнего сегмента. |
| **C** | Пропущен `case structurePanelID` в `reopenCollapsed()` | **Подтверждено (прав Судья 3)** | `reopenCollapsed()` обновлён в `diff-A.patch` и `diff-B.patch`, но в `diff-C.patch` (`internal/core/terminal.go`) вообще не затронут. |
| **C** | Забыты `completionRect` / `renderSignature` | **Подтверждено (правы все 3 судьи)** | В `diff-C.patch` (`internal/core/lsp.go`) нет правок ни для `completionRect`, ни для `renderSignature` — при включённых breadcrumbs попапы смещены на 1 строку. |
| **B** | `structureActive()` не проверяет `st.path == c.doc.Path` | **Подтверждено (правы Судьи 1 и 2)** | `if !st.hasData || len(st.nodes) == 0 || c.doc == nil { return -1 }` — проверки `st.path == c.doc.Path` нет, поэтому при переключении на файл без LSP breadcrumbs и активный узел продолжают ссылаться на символы предыдущего файла. |

---

## 3. Выбор победителя для PR

**Победитель: кандидат `A` (итоговый средний балл `7.80 / 10.0`).**

### Обоснование (стоимость доводки vs качество)
1. **Меньше всего регрессий и визуальных багов в базовом коде:**
   - В отличие от **C**, у **A** нет поломки UTF-8/байтовых срезов в `renderBreadcrumbs`/`rebuildCrumbs`, не пропущен `case structurePanelID` в `reopenCollapsed()`, правильно сдвинуты `completionRect` и `renderSignature`.
   - В отличие от **B**, у **A** нет утечки символов чужого файла в breadcrumbs (`st.path == c.doc.Path` проверяется), реализовано усечение длинных breadcrumbs, клик по имени файла открывает symbol picker (`documentSymbols`), breadcrumbs корректно отключаются в сплитах (`!c.splitValid()`), а состояние `collapsed` сохраняется между обновлениями символов.
2. **Сильный базовый контур тестов и UX:** 12 unit-тестов в `internal/core/structure_test.go` (включая `AllocsPerRun`), единственный среди троих тест конфига (`internal/config/config_test.go`), устойчивый хелпер `toolStripRowOf`, пункты в `palette.go`, полная документация.
3. **Предсказуемая и дешёвая доводка:** оставшиеся дефекты **A** — строго локализованные (1-строчный гард `!c.structure.filtering`, вывод `st.filter` в статусе, удаление лишнего `Text: s.String()`, UTF-16/range из LSP).

---

## 4. Приоритизированный pre-merge чеклист для `A`

### P0 — обязательно до merge (блокирует PR)
- [ ] **Диапазон `Range` и UTF-16 колонки для LSP-символов:** не полагаться на `sym.Range` из старого `parseSymbols` для `EndLine` и сырые `sym.Range.Start.Character` для прыжка. Добавить раздельное сохранение полного `range` (для follow-cursor) и `selectionRange` (для прыжка) с конвертацией UTF-16 → rune-колонка через `positionLineCol` (на стороне `internal/server/lsp.go`).
- [ ] **Конфликт `Space` при активном фильтре:** в `internal/core/core.go` добавить проверку `!c.structure.filtering` перед установкой `c.tileLeader = true` для `panelStructure`.
- [ ] **Отображение и Unicode-безопасность фильтра:** выводить текущий запрос `st.filter` в статусной строке тайла, сделать ввод и `<BS>` rune-безопасными (`[]rune` / проверка printable-символов).

### P1 — желательно до merge
- [ ] **Убрать лишнюю аллокацию запроса:** удалить `Text: s.String()` из `requestStructure()`.
- [ ] **Усечение breadcrumbs и ширина `tag`:** сохранять сегмент имени файла (отбрасывать промежуточные символы); в `renderStructureTile()` не допускать перекрытия имени символа правым `tag`.
- [ ] **Серверный E2E-тест:** добавить `TestLSPStructureFlow` в `internal/server/lsp_test.go` с проверкой `:tile structure`, `:set breadcrumbs` и клика через `c.Mouse(...)`.
- [ ] **Совместимость `breadcrumbRows()` с `markdownPreview`**.

### P2 — улучшения после merge / по желанию
- [ ] Заменить восстановление дерева по имени `Container` на явную иерархию (`Depth` или `Children`).
- [ ] Добавить `<Left>`/`<Right>` и `g`/`G` в `structureKey()`.
- [ ] Обновить `quickHelp` (`F1`) и строку `usage:` команды `:set`.

---

## 5. Что аккуратно позаимствовать из проигравших решений

- **Из `C`:** гард `!c.structure.filtering` в `core.go`; разделение `Range` и `SelRange` с `positionLineCol` в `internal/lsp` + `internal/server/lsp.go`; E2E-тест `TestLSPStructureFlow` и `internal/lsp/structure_test.go` (**без** `lastFrames` в `TestLSPCompletionFlow`).
- **Из `B`:** единый хелпер `Core.textTop()`; видимый индикатор фильтра (`FILTER · <text>`) и rune-безопасный `<BS>`; `ApplyLayout` без захвата фокуса (`showStructurePanel(false)`); строка `usage:` для `:set` и `quickHelp`.
