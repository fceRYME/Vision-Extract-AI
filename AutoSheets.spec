# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('credentials.json', '.'),
        ('algoritm', 'algoritm'),
        ('assets', 'assets'),
    ],
    hiddenimports=[
        'algoritm',
        'algoritm.run_scripts',
        'algoritm.file_access',
        'algoritm.new_entry',
        'algoritm.read_file',
        'algoritm.sheet_file',
        'core_processor',
        'vision_extract',
        'vision_extract.ui.main_window',
        'vision_extract.editor.image_view',
        'PyQt6.QtSvg',
    ],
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
    name='VisionExtractAI',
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
    icon='assets/vision-extract-ai.ico',
)
