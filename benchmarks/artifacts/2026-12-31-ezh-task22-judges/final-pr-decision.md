# Финальное решение для PR: `22-acp-queue-and-steer`

- **Рекомендованная ветка:** `exp/ezh-task22-rest-60m/strata-128k-pi-rpc__22-acp-queue-and-steer` (**`92103e4`**, P1-фиксы: **`d918ad3`**, метка **`D`**)
- **Оценка слепого жюри:** **`8.63 / 10`** — единогласно **3–0** (`8.8` / `8.7` / `8.4`), **0 P0-дефектов**.
- **Стоимость:** `30м 33с`, `197.7K` in / `104.3K` out, `2` compact, `swap Δ = -1 116.38 MB`, оценка GPU `39.14 kJ`.

## Чеклист полировки перед merge (`P1`) — ✅ закрыт в `d918ad3` (`go test -count=1 ./...` зелёный)

1. **`internal/server/acp.go` (`ChatCancel`):** добавить вызов `a.syncQueue()`, чтобы индикатор `working · queued: N` обнулялся мгновенно при `Ctrl-c`, не дожидаясь конца хода.
2. **`internal/server/acp.go` (`runPrompt`):** если второй одновременный запрос вошёл с `!claimed && a.busy`, ставить его в `enqueueFollowUp` вместо молчаливого дропа.
3. **`internal/server/acp_queue.go`:**
   - Заменить `go a.queueCommand(...)` в `handleChatPrompt` на синхронную постановку под мьютексом (исключить перестановку между `/followup` и обычным busy-сообщением).
   - Определить и явно отразить, сбрасывает ли `/queue clear` также `a.steerPending`.
   - В `exit()` симметрично обнулить `a.pendingFollowUp`.
4. **`internal/server/pirpc.go`:** перехватить `/queue clear`, чтобы при простое команда не улетала к `pi` как обычный prompt.
5. **Тесты:** добавить явные кейсы на `/followup` и `Ctrl-c` с непустой очередью; в `core/chat_test.go` проверить вывод `working · queued: 2` через `c.Render(&g)`.
