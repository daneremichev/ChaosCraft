# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['src/chaoscraft/main.py'],
    pathex=['src'],
    datas=[
        ('src/chaoscraft/assets', 'chaoscraft/assets'),
        ('src/chaoscraft/data/affixes/poe2_current.json', 'chaoscraft/data/affixes'),
        ('src/chaoscraft/data/affixes/poe2_sample.json', 'chaoscraft/data/affixes'),
    ],
    hiddenimports=['keyboard'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        # QML/Quick/Pdf не используются (чистое QWidget-приложение)
        'PySide6.QtQml',
        'PySide6.QtQmlModels',
        'PySide6.QtQmlWorkerScript',
        'PySide6.QtQuick',
        'PySide6.QtQuickWidgets',
        'PySide6.QtPdf',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Убираем неиспользуемые Qt-библиотеки (QML/Quick/Pdf) — QWidget-приложение их не использует.
_UNUSED_QT_LIBS = ('Qt6Qml', 'Qt6Quick', 'Qt6Pdf')
a.binaries = [b for b in a.binaries if not any(n in b[0] for n in _UNUSED_QT_LIBS)]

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
