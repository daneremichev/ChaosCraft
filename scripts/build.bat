@echo off
cd /d "%~dp0.."
:: Соберите .exe через этот скрипт, результат в dist/ChaosCraft/.
uv run pyinstaller chaoscraft.spec --clean --noconfirm

if not exist dist\ChaosCraft\data\affixes mkdir dist\ChaosCraft\data\affixes
xcopy /Y src\chaoscraft\data\affixes\poe2_current.json dist\ChaosCraft\data\affixes\
xcopy /Y src\chaoscraft\data\affixes\poe2_sample.json dist\ChaosCraft\data\affixes\

pause
