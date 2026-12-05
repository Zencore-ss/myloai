# MyLoAI Control Center production PyInstaller specification.
# The spec intentionally starts from the active application entry point and
# collects only the myloai package plus its runtime imports.

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

APP_NAME = "MyLoAI Control Center"
APP_EXECUTABLE = "MyLoAI_Control_Center"
PACKAGE = "myloai"
ROOT_DIR = Path(SPECPATH).resolve().parents[1]
ICON_PATH = ROOT_DIR / "packaging" / "assets" / "MyLoAI-icon-dark.png"

hiddenimports = collect_submodules(PACKAGE) + collect_submodules("keyring.backends")
datas = collect_data_files(PACKAGE, include_py_files=False) + copy_metadata("keyring")
datas += [
    (str(ROOT_DIR / "packaging" / "USER_MANUAL.md"), "docs"),
    (str(ROOT_DIR / "docs" / "PLUGIN_SDK.md"), "docs"),
    (str(ROOT_DIR / "docs" / "LEARNING_GUIDE.md"), "docs"),
    # Bundled vendor plugin-signing keyring (used by core.plugin_signing.bundled_keys_dir).
    (str(ROOT_DIR / "src" / PACKAGE / "plugins" / "keys"), "myloai/plugins/keys"),
]

analysis = Analysis(
    [str(ROOT_DIR / "src" / PACKAGE / "__main__.py")],
    pathex=[str(ROOT_DIR / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "ruff"],
    noarchive=False,
)

pyz = PYZ(analysis.pure)

if sys.platform == "darwin":
    exe = EXE(
        pyz,
        analysis.scripts,
        analysis.binaries,
        analysis.datas,
        [],
        name=APP_EXECUTABLE,
        icon=None,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )
    app = BUNDLE(
        exe,
        name=f"{APP_EXECUTABLE}.app",
        icon=None,
        bundle_identifier="com.myloai.controlcenter",
    )
else:
    exe = EXE(
        pyz,
        analysis.scripts,
        exclude_binaries=True,
        name=APP_EXECUTABLE,
        icon=str(ICON_PATH),
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
    )
    app = COLLECT(
        exe,
        analysis.binaries,
        analysis.datas,
        strip=False,
        upx=False,
        name=APP_EXECUTABLE,
    )
