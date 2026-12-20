---
title: "MacBook Pro (Apple M5 Pro, 48 GB)"
date: 2026-12-20
hardware: "Apple M5 Pro 48GB"
os: "macOS 26.6 (25G72)"
tags: [hardware, apple-silicon, metal]
---

# Профиль железа: MacBook Pro (Apple M5 Pro, 48 GB)

Базовая машина для локального запуска и бенчмаркинга LLM.

## Характеристики

| Параметр | Значение |
| --- | --- |
| Модель | MacBook Pro (`Mac17,8`, `MGEC4LL/A`) |
| Чип | Apple M5 Pro |
| CPU | 18 ядер (6 Super + 12 Performance) |
| GPU | 20 ядер, `MTLGPUFamilyApple10` / `MTLGPUFamilyMetal4` (`has tensor = true`, `bfloat`, `f8_e4m3`) |
| Память (Unified Memory) | 48 GB (`51 539 607 552` байт) |
| Доступно GPU (Metal по умолчанию) | `38 338 MiB` (`40 200.90 MB` / ~37.4 GiB, устройство `MTL0`) |
| `iogpu.wired_limit_mb` | `0` (системный дефолт macOS) |
| ОС | macOS 26.6 (Build `25G72`) |
| Внешний дисплей | LG HDR 4K (`3840x2160`, UI `1920x1080 @ 60 Hz`) |

## Бюджет памяти под локальные LLM

При дефолтном `iogpu.wired_limit_mb = 0` macOS выделяет Metal-приложениям до **38 338 MiB (~37.4 GiB)** из 48 GB Unified Memory (остальные ~10.6 GiB зарезервированы под ОС, UI и фоновые процессы).

Практический ориентир по весам моделей (полный offload на GPU):

- **Комфортная зона (веса до ~28–30 GiB):** остаётся 7–9 GiB под длинный контекст (`32K–64K`), `f16` или `q8_0` KV-кэш, `mmproj` и compute-буферы без риска OOM.
- **Пограничная зона (веса ~32–35 GiB):** модель помещается целиком в Metal, но на KV-кэш и граф вычислений остаётся всего **2–5 GiB**. Здесь критичны ограничение контекста (`-c`), Flash Attention (`-fa on`), квантизация KV-кэша (`-ctk q8_0 -ctv q8_0`) и отключение лишнего `mmproj` (`--no-mmproj`), если vision не нужен.
- **Свыше ~36 GiB:** без частичного CPU-offload (например, MoE-экспертов через `-ncmoe` / `--moe-cache-mib`) или увеличения `iogpu.wired_limit_mb` будет OOM / сильный свопинг.

> [!NOTE]
> Внешний 4K-монитор, браузер и IDE также расходуют часть Unified Memory — перед воспроизводимыми бенчмарками стоит закрывать тяжёлые приложения и проверять своп (`sysctl vm.swapusage`).

## Тюнинг лимита Metal-памяти (на будущее)

Если понадобится немного расширить GPU-бюджет для пограничных моделей (например, до 40–42 GiB, оставляя ОС минимум 6–8 GiB), лимит можно временно задать до перезагрузки:

```bash
# Пример: выставить 40960 MiB (~40 GiB)
sudo sysctl iogpu.wired_limit_mb=40960

# Вернуть системный дефолт
sudo sysctl iogpu.wired_limit_mb=0
```

Для честных базовых замеров пока держим стоковое значение (`0`).

## Команды воспроизведения профиля и мониторинга

```bash
# Базовый профиль системы
sw_vers
system_profiler SPHardwareDataType SPDisplaysDataType
sysctl hw.memsize iogpu.wired_limit_mb vm.swapusage

# Проверка доступной Metal-памяти глазами llama.cpp
llama-server --list-devices

# Мониторинг нагрузки GPU / CPU / RAM / мощности во время прогонов
# (macmon работает без sudo: brew install macmon)
macmon
# или встроенный powermetrics:
sudo powermetrics --samplers gpu_power,cpu_power -i 1000
```
