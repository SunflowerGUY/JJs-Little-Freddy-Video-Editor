# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_all

datas = [('FF-V-app_icon.ico', '.'), ('Ffffreddy.mp4', '.'), ('freddy-finish.mp3', '.'), ('ARTWORK/carbon_band.png', '.'), ('ARTWORK/black_levels_parade.png', '.'), ('ARTWORK/cup-of-coffee.png', '.'), ('ARTWORK/gamma_curves.png', '.'), ('ARTWORK/Drag & Drop (transparent, full size).png', '.'), ('ARTWORK/pointing-hand.png', '.'), ('ARTWORK/Pale Blue Buttons/*.png', 'Pale Blue Buttons')]
binaries = []
hiddenimports = []
datas += collect_data_files('customtkinter')
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['LITTLE FREDDY_v4-1-W.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='LITTLE FREDDY_v4-1-W',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['FF-V-app_icon.ico'],
)
