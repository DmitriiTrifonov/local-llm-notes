# Независимый слепой аудит №2 — `20-toolstrip-hints-and-tooltips`

Фокус оценки: архитектурная чистота и минимальность, регрессии и безопасность (включая мышь/координаты/клавиши/`openAgentMenu`), и strictly zero-alloc в `renderToolStrip`.

## Сводная таблица оценок

| Кандидат | ТЗ и полнота (`0–4.0`) | Регрессии и безопасность (`0–2.0`) | Архитектура и минимальность (`0–2.0`) | Тесты и документация (`0–2.0`) | **Итого (`0–10.0`)** |
| --- | ---: | ---: | ---: | ---: | ---: |
| **B** | 4.0 | 2.0 | 1.9 | 1.8 | **9.7** |
| **A** | 3.9 | 1.6 | 1.6 | 1.8 | **8.9** |
| **E** | 3.7 | 1.6 | 1.5 | 1.8 | **8.6** |
| **D** | 3.9 | 1.0 | 1.7 | 1.9 | **8.5** |
| **C** | 1.6 | 0.4 | 0.6 | 0.6 | **3.2** |

---

## Итоговое ранжирование

1. **B — 9.7 / 10** (лучший баланс чистоты, безопасности и минимальности)
2. **A — 8.9 / 10**
3. **E — 8.6 / 10**
4. **D — 8.5 / 10** (сильнейшая архитектура и тесты, но критический баг с `default:` в `toolStripMouse`)
5. **C — 3.2 / 10**

---

## Архитектурный разбор и найденные баги

### Кандидат B (`9.7`)
- **Архитектура:** Эталонная минимальность. Переиспользует `paletteToolStrip` без добавления новых полей в `paletteState`. Вынесен общий хелпер `openToolStripTile(item)`, который используется **и** в `toggleToolStripItem`, **и** в `toolStripContextAction` (нет дублирования `switch item.name`). `toolStripWidthCells = 3` постоянная, цифра при `c.tileLeader` рисуется на месте разделителя (`toolStripIconX+1`) — без сдвига раскладки.
- **Безопасность и регрессии:** Единственный кандидат, который дополнительно сбрасывает `c.tileLeader = false` в `internal/core/mouse.go` (при клике мышью) и в `internal/core/terminal.go` (`FocusEditor`), исключая «залипание» подсказок. В `client_test.go` корректно обновлены обе координаты (`Button1` и `ButtonNone` → `3+4+4`). `openAgentMenu` для `agent` сохранён. `renderToolStrip` строго zero-alloc.
- **Мелкие замечания:**
  - В `toolStripContextAction` ветка toggle проверяет `open`/`focused` вручную (хотя можно было переиспользовать `toggleTileShortcut`).
  - Нет явного `AllocsPerRun` под-кейса с `c.tileLeader = true` (хотя код очевидно не аллоцирует), и в `toolstrip_test.go` не продублирована проверка ПКМ по `agent` (сослался на `agent_tabs_test`).
  - Не поддерживает показ цифр для редакторного `c.leader` (но по ТЗ требуется именно `c.tileLeader`).

### Кандидат A (`8.9`)
- **Архитектура:** Чисто переиспользует `paletteToolStrip` без лишних полей в `paletteState`. Хорошая деталь: текущая сторона дока помечается `detail: "current"`, а свёрнутый тайл при `Open` переоткрывается через `reopenCollapsed`. Однако `toolStripMenuToggleItem` дублирует `switch item.name -> showFunc` из `toggleToolStripItem` и добавляет лишний `dockSideName`. Также `toolStripItemState` вызывается дважды в `openToolStripMenu`.
- **Безопасность и регрессии:**
  - **Баг в `internal/client/client_test.go` (`TestSessionMouse`):** `Button1` обновлён на `3+4+4`, а `ButtonNone` оставлен на `4+4+4` — непреднамеренный 1-символьный drag.
  - Заголовок формируется как `"(Space " + string(item.hotkey) + ")"` без проверки `item.hotkey != 0` (для текущих не-agent элементов безопасно, но защитно хуже).
  - Не сбрасывает `c.tileLeader` при клике мышью / `FocusEditor`.
- **Zero-alloc:** `renderToolStrip` и `c.toolStripHints()` строго без аллокаций.
- **Тесты:** Сильное покрытие состояний (hidden/focused/unfocused/collapsed + смена стороны в свёрнутом виде), но тест подсказок выставляет bool-флаги напрямую вместо реальных `keys(c, " ")`/`<Esc>`. Нет `AllocsPerRun` с активными подсказками.

### Кандидат E (`8.6`)
- **Архитектура:** Чистый `paletteToolStrip` без новых полей в `paletteState`, удачное переиспользование `paletteItem.line` для хранения индекса строки и `c.toggleTileByID`. Но `toolStripOpenFunc` не переиспользован в `toggleToolStripItem` (частичное дублирование), и в `openToolStripMenu` использован лишний `fmt.Sprintf` (не на render-пути).
- **Безопасность и регрессии:**
  - **Архитектурный/UX минус:** `toolStripWidth()` динамически меняется `3 → 4` при `c.tileLeader == true`. На каждое нажатие `Space` в сфокусированном тайле **весь макет (тайлы, редактор, сплиты) смещается вправо на 1 колонку и дёргается обратно** на следующей клавише.
  - `client_test.go` обновлён корректно (обе строки `3+4+4`). `openAgentMenu` сохранён.
  - Не сбрасывает `c.tileLeader` при клике мышью / `FocusEditor`. Мелкий огрех в имени: `" Db "` и `"Dock left"` с маленькой буквы.
- **Zero-alloc:** `renderToolStrip` строго без аллокаций.
- **Тесты:** Хорошие реальные кейсы через `keys(c, " ")`, `<Esc>`, `Space 2`, проверка ПКМ-меню и `agent`. Нет `AllocsPerRun` с активным `tileLeader`.

### Кандидат D (`8.5`)
- **Архитектура:** Лучшее переиспользование существующих примитивов в репозитории — `c.toggleTileShortcut(string(target.hotkey))` и `c.exec("tile " + target.name + " ...")`, без новых полей в `paletteState`. Подсказки вынесены в `renderToolStripHints(g)` и рисуются после blit в `layout.go` на колонке `x = w` (сразу справа от разделителя — явно допускается ТЗ, но при активном лидере временно перекрывает 1-й столбец соседа).
- **Безопасность и регрессии:**
  - **Критический баг в `internal/core/toolstrip.go` (`toolStripMouse`):** замена `else if m.Action == Press` на `default:` приводит к тому, что события `Release`, `Drag`, `WheelUp`/`WheelDown` на строке иконки тоже вызывают `toggleToolStripItem(item)`! На обычном клике мыши (Press + Release) тайл будет открываться и тут же сворачиваться (двойное переключение).
  - В остальном безопасно: `client_test.go` обновлён корректно на обеих строках, `c.tileLeader, c.leader = false, false` сбрасываются при клике/ПКМ по полосе, `fullTerminalIndex() >= 0` учтён, `openAgentMenu` сохранён.
- **Zero-alloc:** `renderToolStrip` и `renderToolStripHints` строго без аллокаций — **единственный кандидат**, который явно проверил это в `TestToolStripRenderDoesNotAllocate` с `c.tileLeader = true`.
- **Тесты и документация:** Самый полный и качественный набор тестов среди всех кандидатов.

### Кандидат C (`3.2`)
- **Архитектура:** Загрязняет `paletteState` тремя лишними полями (`itemLabel`, `itemHotkey`, `itemCommand`) вместо использования существующих полей `paletteItem`. Мёртвая ветка `if item.name == "agent"` внутри `openToolStripContextMenu`, которая к тому же уже перезаписала `c.palette`. Нестандартная математика строк в `paletteMouse` (`m.Y - y - 1`).
- **Критичные баги и регрессии:**
  1. **Не обновлён `internal/client/client_test.go` (`TestSessionMouse`)** — кликает по `4+4+4`, гарантированное падение теста после сужения полосы до `3`.
  2. **Сломанная логика меню:** пункты `Open` и `Focus` оба вызывают `toggleToolStripItemByCommand`, из-за чего нажатие `Focus` на открытом нефокусированном тайле **сворачивает (прячет) его** вместо фокусировки.
  3. **Нет действий докинга** (`Left`/`Right`/`Bottom`/`Top`) и **не отображается хоткей `Space <n>`** (`itemHotkey` сохраняется, но нигде не выводится).
  4. **`paletteToolStripContext` не добавлен в `paletteAcceptsQuery()`** — ввод букв запускает фильтрацию как в поиске.
  5. **`paletteRect()` задаёт `height = min(4, c.h)`** для рамки с 3 пунктами и строкой подсказки (нужно минимум 5 строк — последний пункт `Hide` обрезается), плюс отсутствует clamping `x`/`y` по границам экрана.
  6. Нет проверки границ для `c.palette.selected` в `paletteActivate`.
- **Zero-alloc:** Сам `renderToolStrip` остаётся zero-alloc.
- **Тесты:** Слабые проверки (в `TestToolStripTileLeaderHints` после `c.tileLeader = false` проверяется иконка, а не разделитель `'│'`; нет проверок `Focus`/`Hide`/`agent`/сброса подсказок по клавишам; дублирующаяся проверка `if !c.projectOpen()`).

---

## Рекомендация

Выбирать **кандидата B (`9.7`)** как единственную полностью чистую, минимальную и безопасную реализацию без единой регрессии. При желании после слияния можно добавить из **D** явный zero-alloc тест в `TestToolStripRenderDoesNotAllocate` с `c.tileLeader = true`.
