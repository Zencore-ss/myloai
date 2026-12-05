# Installing and Launching MyLoAI Control Center

**MyLoAI Control Center** is the end-user product name. The active Python package and import namespace are `myloai`; the installed command is `myloai`. The former `locallama_gui` namespace and `locallama-gui` command are not current interfaces.

## Install for end users

Use a native artifact from [MyLoAI Control Center GitHub Releases](https://github.com/Zencore-ss/myloai/releases) when an artifact for your platform is published.

| Platform | Artifact |
|---|---|
| Windows | Bundled MyLoAI Control Center `.exe` installer |
| macOS | Bundled `.dmg` application |
| Debian/Ubuntu Linux | amd64 `.deb` package |
| Portable Linux | AppImage |
| Arch Linux | `PKGBUILD` package recipe |

The Windows, macOS, Debian, and AppImage artifacts bundle the application runtime. They do not require a separate Python installation, pip, Git, or PyInstaller at runtime. The Arch package recipe uses system Python and its package dependencies.

Install and start an LLM backend separately. For the default local Ollama profile, MyLoAI expects the service at:

```text
http://localhost:11434
```

MyLoAI does not bundle model weights. Use the first-run wizard or **Models → Browse & Pull Models...** to obtain a model from the configured backend.

## Production launch methods

- Linux package command: `myloai`
- Debian bundled executable: `/opt/myloai/MyLoAI_Control_Center`
- AppImage entry point: `AppRun`
- Bundled executable identity: `MyLoAI_Control_Center`

Use the desktop application entry installed by the native package when available. These production launch methods do not depend on the repository's development launcher scripts.

## Source/development launch

The source workflow is for developers. It requires Python 3.11 or newer and an installed editable package.

From a checkout of the active repository:

```bash
git clone https://github.com/Zencore-ss/myloai.git
cd myloai

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"

python -m myloai
```

The editable installation makes the `src/myloai` package importable in the development environment. The installed console entry point is also available:

```bash
myloai
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Then install with `python -m pip install -e ".[dev]"` and launch with `python -m myloai` or `myloai`.

## Development launcher helpers

The repository also contains development-only launcher and desktop-entry helpers:

```bash
./scripts/install-launcher --dry-run
./scripts/install-desktop-entry --dry-run
```

These commands preview the development helper behavior. They are not required for native production installations and do not replace the editable Python installation described above.

## Documentation opened from the application

- **Help → Documentation** opens the bundled end-user manual.
- **Plugins → Developer Mode** opens the bundled Plugin SDK documentation.

For production build prerequisites and platform-specific build commands, see [Building MyLoAI](BUILDING.md).
