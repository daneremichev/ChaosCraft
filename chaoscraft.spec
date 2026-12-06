# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

block_cipher = None

# DLL Qt (обязательно для PySide6 в onedir)
pyside6_binaries = collect_dynamic_libs('PySide6')

# Плагины QtMultimedia + audio (без них звук в exe не работает)
pyside6_multimedia_datas = collect_data_files(
    'PySide6',
    includes=['plugins/multimedia/*', 'plugins/audio/*'],
)
a = Analysis(
    ['src/chaoscraft/main.py'],
    pathex=['src'],
    binaries=pyside6_binaries,
    datas=[
        ('src/chaoscraft/assets', 'chaoscraft/assets'),
        ('src/chaoscraft/data/affixes/poe2_current.json', 'chaoscraft/data/affixes'),
        ('src/chaoscraft/data/affixes/poe2_sample.json', 'chaoscraft/data/affixes'),
    ] + pyside6_multimedia_datas,
    hiddenimports=['pyautogui', 'pyperclip', 'pynput', 'PySide6', 'pydirectinput', 'psutil', 'win32api', 'win32gui', 'win32process', 'PySide6.QtMultimedia', 'PySide6.QtMultimediaWidgets', 'keyboard'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ChaosCraft',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    copyright=('Copyright 2026',),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ChaosCraft',
)
