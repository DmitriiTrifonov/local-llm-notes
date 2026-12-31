# RE Suite v1: `nemotron-cascade-3-q5-budget`

- **Модель:** `nemotron-cascade-3-128k` (`--provider local`)
- **Итого:** **1/6** (`1182.6s`)
- **Swap:** `3842.31 → 3834.31 MB`

| Задача | Вердикт | Wall (s) | Детали | Swap Δ (MB) |
| --- | :---: | ---: | --- | ---: |
| `re_checksum_c` | **TIMEOUT** | 300.0 | missing reimpl.c | +0.0 |
| `re_struct_layout` | **PASS** | 81.5 | layout matched (24 bytes, all 5 offsets) | +0.0 |
| `re_state_machine` | **TIMEOUT** | 300.0 | missing answer.txt | -8.0 |
| `re_xor_config` | **TIMEOUT** | 300.0 | exact match | +0.0 |
| `re_bitpack_decoder` | **FAIL** | 73.2 | missing decode.c | +0.0 |
| `re_audit_overflow` | **FAIL** | 127.9 | missing audit.json | +0.0 |
