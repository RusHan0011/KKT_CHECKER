# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['KKT_CHECKER.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\\\Program Files\\\\Google\\\\Chrome\\\\chromedriver-win64\\\\chromedriver.exe', '.'), ('logo1.png', '.')],
    hiddenimports=['selenium', 'PySide6'],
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
    name='KKT_CHECKER',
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
    icon=['icon1.ico'],
)
