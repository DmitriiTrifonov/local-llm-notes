# Отчёт независимого слепого судьи №3 (тесты, читаемость, поддерживаемость, готовность к PR)

Задача: `20-toolstrip-hints-and-tooltips`. Оценка выполнена строго по предоставленным анонимным файлам (`task-spec.md`, `diff-A.patch`–`diff-E.patch`).

## 1. Итоговая таблица оценок

| Ранг | Кандидат | ТЗ и полнота (0..4.0) | Регрессии и безопасность (0..2.0) | Архитектура и минимальность (0..2.0) | Тесты и документация (0..2.0) | Итого (0..10.0) |
|---:|:---:|---:|---:|---:|---:|---:|
| 1 | **B** | 3.9 | 2.0 | 1.9 | 1.8 | **9.6** |
| 2 | **D** | 3.9 | 1.4 | 1.9 | 2.0 | **9.2** |
| 3 | **A** | 3.8 | 1.8 | 1.6 | 1.7 | **8.9** |
| 4 | **E** | 3.5 | 1.6 | 1.5 | 1.5 | **8.1** |
| 5 | **C** | 1.5 | 0.8 | 0.5 | 0.5 | **3.3** |

---

## 2. Матрица покрытия тестов и проверок

| Критерий | A | B | C | D | E |
|---|:---:|:---:|:---:|:---:|:---:|
| Ширина `3` и отсутствие цифр в idle | Да (все строки) | Да (все строки) | Частично (баг в ассерте) | Да (все строки) | Да (все строки) |
| Появление/очистка подсказок `tileLeader` | Прямое присвоение флагов (`tileLeader`, `leader`) | Реальные клавиши (`Space`, `<Esc>`, `1`) | Только `tileLeader = true` (без очистки) | Реальные клавиши (`Space`, `1`, `<Esc>`, оба лидера) | Реальные клавиши (`Space`, `<Esc>`, `2`) |
| ПКМ-меню: имя + `Space <n>` | Да (`Project (Space 1)`) | Да (`Project (Space 1)`, `DB (Space 8)`) | Нет хоткея | Да (`Structure` / `Space 2`) | Да (`Project` / `Space 1`, но `" Db "`) |
| ПКМ-меню: `Open` / `Focus` / `Hide` | Все 3 + collapsed | Все 3 | Только `Open` | Все 3 | `Open` + проверка метки `Hide` (без активации) |
| ПКМ-меню: dock sides | `Bottom`, `Right` (вкл. collapsed) | `Right` (открытие скрытого) | Отсутствуют | `Right` (перенос открытого) | `right` (перенос открытого) |
| Сохранение `openAgentMenu` в `toolstrip_test.go` | Нет (опора на `agent_tabs_test.go`) | Нет (опора на `agent_tabs_test.go`) | Нет | Да | Да |
| `AllocsPerRun` с активными подсказками | Нет (только idle) | Нет (только idle) | Нет | **Да** | Нет (только idle) |
| `internal/client/client_test.go` (`TestSessionMouse`) | Частично (`ButtonNone` остался `4+4+4`) | Да (обе строки) | **Не обновлён** | Да (обе строки) | Да (обе строки) |

---

## 3. Разбор кандидатов (A–E)

### Кандидат **B** — **9.6 / 10** (готов к merge)
- **Тесты:** Сильные end-to-end сценарии через `keys(c, ...)`: проверяются idle-разделители на всех строках, появление цифр при `Space`, очистка по `<Esc>` и по завершающей цифре `1`, полное меню (`Open`/`Focus`/`Hide`, все 4 стороны, `Dock Right`), а также отдельный тест `TestToolStripContextMenuDBLabel`. Обе строки в `client_test.go` (`Button1` и `ButtonNone`) корректно обновлены под ширину `3`.
- **Читаемость и поддерживаемость:** Выделен хелпер `openToolStripTile`, переиспользованный и в `toggleToolStripItem`, и в `toolStripContextAction` — дублирования `switch item.name` нет. Добавлена защитная очистка `c.tileLeader = false` в `internal/core/mouse.go` и `FocusEditor` (`internal/core/terminal.go`), чтобы подсказки никогда не «залипали». Сдвигов раскладки нет (цифра временно заменяет `│`).
- **Что поправить до merge:**
  1. Добавить проверку `testing.AllocsPerRun` при `c.tileLeader = true`.
  2. Явно проверить в `toolstrip_test.go`, что ПКМ по `agent` открывает `paletteAgents`.
  3. Убрать лишнее изменение сводных счётчиков в заголовке `docs/tasks/README.md` (достаточно обновить строку задачи 20).

### Кандидат **D** — **9.2 / 10** (лучшие тесты и минимализм, но есть 1 регрессия)
- **Тесты:** **Эталонный набор** среди всех кандидатов — единственный дифф, который явно проверяет `testing.AllocsPerRun(50, ...)` при `c.tileLeader = true`. Есть end-to-end тесты для `tileLeader` и `leader`, полный цикл `Open`/`Focus`/`Hide`/`Dock Right`, проверка `Esc`, `paletteMove(1)` и `agent` -> `paletteAgents`. Обе строки в `client_test.go` обновлены.
- **Читаемость и поддерживаемость:** Очень компактный и идиоматичный код: переиспользует `c.toggleTileShortcut` и `c.exec("tile " + target.name + " " + side)` вместо дублирования логики. `paletteState.detail` чисто используется для `Space <n>`. `renderToolStripHints` рисуется в `renderBase` поверх blit и не затирает разделитель `│`.
- **Критический дефект / что поправить до merge:**
  1. В `toolStripMouse` ветка `else if m.Action == Press` заменена на `default:`: **любое** событие мыши кроме `Context` (`Release`, `WheelUp`/`WheelDown`, `Drag`) над полосой вызовет `toggleToolStripItem`. Нужно вернуть `case m.Action == Press:`.
  2. Учитывать, что отрисовка подсказки по `x = w` временно перекрывает первый столбец соседнего тайла/gutter (допустимо по ТЗ, но стоит проверить визуально).
  3. Убрать лишнюю правку счётчиков в шапке `docs/tasks/README.md`.

### Кандидат **A** — **8.9 / 10** (хороший код и UX, мелкие недочёты)
- **Тесты:** Очень читаемый `TestToolStripRightClickMenu` с удобными хелперами (`activateToolStripMenuAction`, `toolStripMenuToggleLabel`); покрывает hidden, focused, unfocused и collapsed (с сохранением стороны дока после `reopenCollapsed`). Однако `TestToolStripHintsOnlyWhileLeader` выставляет `c.tileLeader`/`c.leader` напрямую вместо реальных нажатий клавиш, нет проверки `agent` и нет `AllocsPerRun` с включёнными подсказками.
- **Читаемость и поддерживаемость:** Приятная UX-деталь `detail: "current"` для текущей стороны дока и аккуратное обновление `docs/tasks/README.md` без лишних правок шапки. Из минусов: дублирование `switch item.name` в `toolStripMenuToggleItem` (параллельно с `toggleToolStripItem`), двойной вызов `c.toolStripItemState(item)` в `openToolStripMenu` и магическое смещение `toolStripMenuDock = 100` с обратным маппингом `dockSideName`.
- **Что поправить до merge:**
  1. В `internal/client/client_test.go` обновить вторую строку `InjectMouse` (`ButtonNone`): сейчас там осталось `4+4+4` вместо `3+4+4`.
  2. Прогнать leader-подсказки через `keys(c, " ")`/`<Esc>`/`1` и добавить `AllocsPerRun` с активным `tileLeader`.
  3. Переиспользовать общий хелпер открытия тайла вместо дублирования `switch item.name`.

### Кандидат **E** — **8.1 / 10** (рабочий, но с layout jitter и неполными тестами)
- **Тесты:** Есть end-to-end проверка `Space`, `<Esc>` и `Space 2`, проверка `agent` -> `paletteAgents`, обе строки в `client_test.go` обновлены. Не протестированы активация `Focus`, активация `Hide` и `AllocsPerRun` с `tileLeader = true`.
- **Читаемость и поддерживаемость:** Простой код, но есть архитектурный минус — `toolStripWidth()` расширяется с `3` до `4` при `c.tileLeader == true`, что вызывает **сдвиг всей раскладки** на 1 колонку при каждом нажатии `Space` в тайле. Также `toolStripOpenFunc` дублирует `switch item.name`, для заголовка `db` получится `" Db "` вместо `" DB "`/`" Database "`, а поле `paletteItem.line` перегружено под индекс строки tool strip.
- **Что поправить до merge:**
  1. Не менять ширину `toolStripWidth()` при `tileLeader` (подменять ячейку разделителя, как в A/B, или рисовать overlay, как в D).
  2. Дописать тесты для `Focus`, `Hide` и `AllocsPerRun` с подсказками; исправить заголовок для `db`.
  3. Устранить дублирование `switch item.name` и лишние правки счётчиков в шапке `docs/tasks/README.md`.

### Кандидат **C** — **3.3 / 10** (не готов к PR)
- **ТЗ и безопасность:** В контекстном меню отсутствуют и хоткей `Space <n>`, и действия докинга. Все 3 пункта (`Open`, `Focus`, `Hide`) показываются всегда, `Open` и `Focus` выполняют одинаковый `toggleToolStripItemByCommand`, а `height = min(4, c.h)` в `paletteRect` обрезает третий пункт. Не обновлён `paletteAcceptsQuery` для `paletteToolStripContext`. `internal/client/client_test.go` **не обновлён** (координата осталась `4+4+4`).
- **Архитектура:** В `paletteState` добавлены 3 лишних поля (`itemLabel`, `itemHotkey`, `itemCommand`), в `paletteMouse` вклеен хрупкий спец-кейс для `Press`, в `openToolStripContextMenu` оставлен мёртвый код проверки `agent` после перезаписи `c.palette`.
- **Тесты:** `TestToolStripTileLeaderHints` при `tileLeader = false` проверяет `icon.Ch` вместо колонки разделителя `toolStripDividerX` и не тестирует очистку лидера. В `TestToolStripRightClickContextMenu` дублируется одна и та же проверка `!c.projectOpen()`. В `TestToolStripIconsSingleWidthAndFocusedStyle` сломана строка форматирования в `t.Fatalf` (3 плейсхолдера/аргумента, при этом один не проверяется).

---

## 4. Итоговое ранжирование и рекомендация к PR

1. **B (9.6)** — **легче и безопаснее всего влить прямо сейчас**: чистая архитектура без регрессий, без сдвига раскладки и с хорошей защитой от залипания `tileLeader`.
2. **D (9.2)** — **лучшие тесты и самый минимальный код**; после исправления одной строки (`default:` → `case m.Action == Press:` в `toolStripMouse`) выходит на один уровень с B.
3. **A (8.9)** — надёжный кандидат с хорошим UX (`current` у стороны дока), требует мелкой правки `ButtonNone` в `client_test.go` и усиления тестов подсказок.
4. **E (8.1)** — рабочий, но нежелательный из-за дёргания ширины полосы `3 <-> 4`.
5. **C (3.3)** — отклонить / переделать с нуля.
