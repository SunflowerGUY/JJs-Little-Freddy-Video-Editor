# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_all

datas = [('FF-V-app_icon.ico', '.'), ('Ffffreddy.mp4', '.'), ('freddy-finish.mp3', '.'), ('skins/[[]SDS-SKIN] light aluminmium.json', 'skins'), ('skin engine', 'skin engine'), ('ARTWORK/carbon_band.png', '.'), ('ARTWORK/black_levels_parade.png', '.'), ('ARTWORK/cup-of-coffee.png', '.'), ('ARTWORK/gamma_curves.png', '.'), ('ARTWORK/Drag & Drop (transparent, full size).png', '.'), ('ARTWORK/pointing-hand.png', '.'), ('ARTWORK/Pale Blue Buttons/*.png', 'Pale Blue Buttons')]
binaries = []
hiddenimports = []
datas += collect_data_files('customtkinter')
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['LITTLE FREDDY_v4-23-W.py'],
    pathex=['skin engine/engine'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Never used by Freddy; scipy's optional imports dragged them in (a 423 MB EXE, slow to start).
    excludes=['torch', 'torchvision', 'torchaudio', 'functorch', 'transformers', 'gradio', 'cv2', 'numba', 'llvmlite', 'onnxruntime', 'av', 'pandas', 'matplotlib', 'networkx', 'sklearn', 'IPython'],
    noarchive=False,
    optimize=0,
)
# This folder still holds older engine files with the same names (v4-4 uses them), and PyInstaller
# would take those. Pack the shared engine's own instead.
import os
a.pure = [(name, os.path.abspath(f'skin engine/engine/{name}.py') if name in ('jj_rack_skins', 'jj_rack_skins_ctk') else path, kind)
          for name, path, kind in a.pure]
pyz = PYZ(a.pure)
# Shown at once, while the EXE unpacks and Freddy starts (the script closes it).
splash = Splash('ARTWORK/splash.png', binaries=a.binaries, datas=a.datas,
                max_img_size=(1920, 1080), always_on_top=False)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    splash,
    splash.binaries,
    [],
    name='LITTLE FREDDY_v4-23-W',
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
