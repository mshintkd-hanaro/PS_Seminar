# -*- mode: python ; coding: utf-8 -*-
# hanaro.spec — PyInstaller build spec for HANARO POOMSAE SEMINAR
#
# Build command:  pyinstaller hanaro.spec
# Output:         dist/HANARO_POOMSAE_SEMINAR/

import os
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT

# ── Collect all HTML/JS files to bundle ──
HTML_FILES = [
    ('setup.html',            '.'),
    ('display_scoring.html',  '.'),
    ('operator_scoring.html', '.'),
    ('judge.html',            '.'),
    ('mobile_input.html',     '.'),
    ('report.html',           '.'),
    ('lang.js',               '.'),
    ('server.py',             '.'),
]

# Assets
ASSET_FILES = [
    ('assets/icon.ico',            'assets'),
    ('assets/icon_44.png',         'assets'),
    ('assets/icon_150.png',        'assets'),
    ('assets/icon_StoreLogo.png',  'assets'),
]

all_datas = HTML_FILES + ASSET_FILES

# ── Launcher (GUI entry point) ──
launcher = Analysis(
    ['launcher.py'],
    pathex=['.'],
    binaries=[],
    datas=all_datas,
    hiddenimports=[
        'tkinter', 'tkinter.messagebox',
        'waitress', 'waitress.server',
        'server',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=['matplotlib', 'numpy', 'pandas', 'scipy'],
    noarchive=False,
)

pyz = PYZ(launcher.pure, launcher.zipped_data)

exe = EXE(
    pyz,
    launcher.scripts,
    [],
    exclude_binaries=True,
    name='HANARO_POOMSAE_SEMINAR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='assets/icon.ico',
    version='version_info.txt',
)

coll = COLLECT(
    exe,
    launcher.binaries,
    launcher.zipfiles,
    launcher.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='HANARO_POOMSAE_SEMINAR',
)
