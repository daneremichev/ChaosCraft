# ChaosCraft

Automation for crafting in Path of Exile 2 via chaos slam.

> ⚠️ **Обязательно используйте английский клиент игры.**
>
> База аффиксов и парсер предметов работают только с **английским** текстом Path of Exile 2.
> Если клиент игры переключён на другой язык (например, русский), программа не сможет
> распознать скопированный предмет и не остановится на нужном аффиксе.
>
> Перед использованием переключите язык Path of Exile 2 на **English**.

## Как собрать exe

Для сборки исполняемого файла выполните следующий шаг:

1. Откройте терминал в корне проекта.
2. Запустите скрипт сборки: `scripts\build.bat`.
3. Результат будет находиться в папке `dist/ChaosCraft/` (файл `ChaosCraft.exe`).

## Если антивирус ругается

При запуске собранного `.exe` файла ваш антивирус может выдать ложное срабатывание. Это стандартное поведение для приложений, упакованных с помощью PyInstaller. 

**Решение:** Добавьте папку с приложением или сам файл `ChaosCraft.exe` в исключения вашего антивируса.

## Как обновить базу аффиксов

* **Автоматически:** нажать в программе «Обновить базу аффиксов».
* **Вручную:** скачать новый `poe2_current.json` (или сгенерировать через `scripts/update_affix_db.py`) и положить его в папку `data/affixes/` рядом с `ChaosCraft.exe`, заменив старый файл.
* **Откат:** удалите файл `data/affixes/poe2_current.json` — программа будет использовать встроенную базу данных.

### How to Start Crafting
1. Click the **Orb** button in the Calibration row and adjust the red square to fit the currency cell (scroll to resize, click to confirm).
2. Click the **Item** button and adjust the square to fit the item cell.
3. Select the Base Type and Target Affix (you can add multiple affixes using the **+** button).
4. Set the Orbs Limit.
5. Click **Start**. Switch to the game window immediately.
6. The bot will stop automatically when it finds any of the target affixes or runs out of orbs.