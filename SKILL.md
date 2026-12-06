---
name: chaoscraft-dev
description: >
  Expert knowledge for developing ChaosCraft — a PySide6 GUI bot for crafting
  in Path of Exile 2. Use when working on UI, crafting logic, input simulation,
  or any code inside src/chaoscraft/.
---

# ChaosCraft Development Guidelines

## Architecture Rules
- Layers: `ui -> services -> domain / io`. Reverse imports are strictly forbidden.
- UI must not contain business logic. Services orchestrate domain and IO.
- All code must pass `ruff` and `mypy`. No `print()` — use `logging`.

## Critical Mechanics (never break these)
1. **Shift key**: Pressed once before the crafting loop, released only in a `finally` block. The game resets the stuck orb if Shift is released early.
2. **Input**: Only `pydirectinput` for in‑game clicks and keys. `pyautogui` and `pynput` are ignored by the game.
3. **Ctrl+C**: Sent via `pydirectinput` with hardware scan codes while Shift is held.
4. **DPI scaling**: Click coordinates are multiplied by `devicePixelRatio` to match physical pixels.
5. **Multi‑target**: The bot stops when **any** affix from `current_targets` is found on the item.

## UI Rules
- Use `QGridLayout` for the main window.
- Calibration: `CellCalibrator` (a 1×1 square that follows the cursor, resizes with mouse wheel, click to confirm).
- Dynamic affix rows: added directly to the main grid, shifted up/down on add/remove.
- Log panel toggle arrow must be aligned with `?`, `+`, and `✕` buttons in the rightmost column.

## Known State (v1.0)
- All core features implemented: calibration, multi‑target, T1–T8 tiers, Waystone without tiers, sound, logs, auto‑focus.
- Project is a release candidate. Do not suggest unrequested features or large refactors.

## When in doubt
- Read `DECISIONS.md` and `AGENTS.md` in the repo root.
- Follow the existing code style and patterns.
