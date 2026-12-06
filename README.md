# ChaosCraft

Automation for crafting in Path of Exile 2 via chaos slam.

> ⚠️ **You must use the English game client.**
>
> The affix database and the item parser only work with the **English** text of Path of Exile 2.
> If the game client is switched to another language (e.g. Russian), the app cannot recognize
> the copied item and will not stop on the target affix.
>
> Switch the Path of Exile 2 language to **English** before using the app.

## How to build the exe

To build the executable, follow these steps:

1. Open a terminal in the project root.
2. Run the build script: `scripts\build.bat`.
3. The result will be in `dist/ChaosCraft/` (the `ChaosCraft.exe` file).

## If your antivirus complains

When running the built `.exe`, your antivirus may show a false positive. This is standard
behavior for applications packaged with PyInstaller.

**Solution:** Add the app folder or the `ChaosCraft.exe` file to your antivirus exclusions.

## How to update the affix database

* **Automatically:** click "Update Affix Database" in the app.
* **Manually:** download a new `poe2_current.json` (or generate it via `scripts/update_affix_db.py`) and place it in the `data/affixes/` folder next to `ChaosCraft.exe`, replacing the old file.
* **Rollback:** delete `data/affixes/poe2_current.json` — the app will fall back to the bundled database.

## How to start crafting

1. Click the **Orb** button in the Calibration row and adjust the red square to fit the currency cell (scroll to resize, click to confirm).
2. Click the **Item** button and adjust the square to fit the item cell.
3. Select the Base Type and Target Affix (you can add multiple affixes using the **+** button).
4. Set the Orbs Limit.
5. Click **Start**. Switch to the game window immediately.
6. The bot will stop automatically when it finds any of the target affixes or runs out of orbs.
