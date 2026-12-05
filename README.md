# MyLoAI Control Center

MyLoAI Control Center is a native desktop application for working with local and remote large language model (LLM) services. It brings chat, model operations, provider configuration, saved conversations, prompts, agent profiles, plugins, and diagnostics into one PySide6 application.

The active project is **MyLoAI Control Center**. The Python package and import namespace are `myloai`; the installed command is `myloai`.

## What it does

- **Chat:** create conversations, stream responses, stop generation, retry or regenerate responses, and edit or remove messages.
- **Model management:** browse curated Ollama recommendations, pull and push models, clone or delete models, create models from Modelfiles, and inspect model templates.
- **Provider configuration:** connect to a local Ollama service or an OpenAI-compatible API, including compatible llama.cpp servers.
- **Conversation and prompt management:** save, open, import, and export chats; create, organize, import, and export reusable system prompts.
- **Generation settings:** adjust sampling and context parameters, save parameter presets, and select the available reasoning mode.
- **Agent profiles:** create, edit, import, and export profiles. Selecting a profile in the toolbar applies its configured model, linked system prompt, and reasoning setting to the chat session; the `no_tools` execution policy can disable tool use.
- **Plugins:** install Python plugin files, inspect manifests, enable trusted plugins, and add extension points such as chat interceptors and Qt panels.
- **Diagnostics:** inspect application logs, captured console output, model-operation status, redacted request data, and streamed response output.

The `GR00T-User-706/locallama-gui` repository is the historical archive. The active repository is `Zencore-ss/myloai`.

## Features

- Multi-provider LLM control center: Ollama, OpenAI-compatible, and llama.cpp server profiles with per-endpoint credentials stored in the OS keyring.
- Chat with streaming, sessions, system-prompt management, and reusable agent profiles (toolbar agent picker applies the agent's model, system prompt, and reasoning mode).
- Plugin SDK with static-manifest discovery, explicit trust, enable/disable/reload/uninstall lifecycle, and tool/command/chat-interceptor/memory-provider/UI-panel registration. See [docs/PLUGIN_SDK.md](docs/PLUGIN_SDK.md).
A feature's presence in the interface does not remove its external requirements. Provider availability, authentication, model availability, and backend support still determine whether an operation can complete.

## Supported providers

| Provider type | Expected service |
|---|---|
| `ollama` | Ollama API, defaulting to `http://localhost:11434` |
| `openai` | An OpenAI-compatible API |
| `llama.cpp` | A llama.cpp server exposing an OpenAI-compatible API |

For OpenAI-compatible services, use the base URL expected by that service. Many servers expose their compatible API beneath `/v1`, for example `http://localhost:8080/v1`. MyLoAI appends the `/models` and `/chat/completions` paths to the configured base URL.

MyLoAI is a client. It does not include model weights or host an inference server. Install and run the backend separately, and make sure the selected model exists on that backend.

## Install for everyday use

Use a native installer from [GitHub Releases](https://github.com/Zencore-ss/myloai/releases) when an artifact for your platform is published.

| Platform | Distribution |
|---|---|
| Windows | Bundled `.exe` installer |
| macOS | Bundled `.dmg` application |
| Debian/Ubuntu Linux | amd64 `.deb` package |
| Portable Linux | AppImage |
| Arch Linux | `PKGBUILD` package recipe |

The bundled Windows, macOS, Debian, and AppImage builds include the application runtime. They do not require you to install Python or use pip. The Arch package recipe uses the system Python and package dependencies.

A backend such as [Ollama](https://ollama.com/download) is a separate installation. MyLoAI's first-run wizard checks the configured local Ollama connection and can pull a starter model when the service is reachable.

## First launch

1. Install and start a supported backend. For a default local Ollama setup, the service should be reachable at `http://localhost:11434`.
2. Launch **MyLoAI Control Center**.
3. On first launch, follow the setup wizard. It reports logical CPU count and system RAM, recommends a starter model using system RAM, and checks the configured backend connection.
4. If Ollama is reachable, choose whether to pull the selected starter model during setup.
5. If the service is not reachable, the wizard still saves the selected default model and provider settings. Install or start the backend, then use **Models → Browse & Pull Models...** later.

The hardware recommendation is a rough starting point based on system RAM. It is not a benchmark and does not guarantee that a model will fit or run well on every CPU/GPU configuration.

## Configure a provider

Open **Settings → API Endpoints**.

For each provider profile, configure:

- **Name:** a label shown in MyLoAI.
- **Type:** `ollama`, `openai`, or `llama.cpp`.
- **Base URL:** the API root used by the service.
- **API Key:** only when the provider requires one.
- **Enabled:** the profile's saved enabled/disabled setting.

Save the profile, then select the provider/model exposed by the application. For Ollama, the default local endpoint is `http://localhost:11434`. For OpenAI-compatible services, include any required API prefix such as `/v1`.

Provider API keys are stored through the operating system credential store. MyLoAI excludes API keys from its `config.json` file. A working system keyring/credential-store backend is required when a provider needs a key.

## Build from source

Source installation is intended for developers, not ordinary end users.

Requirements: Python 3.11 or newer, a supported desktop environment, and a separately running LLM backend.

```bash
git clone https://github.com/Zencore-ss/myloai.git
cd myloai

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -e ".[dev]"
python -m myloai
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Then install the project with `python -m pip install -e ".[dev]"` and launch it with `python -m myloai`.

The installed console command is also available after installation:

```bash
myloai
```

See [Building MyLoAI](docs/BUILDING.md) for production-build requirements and platform-specific packaging commands.

## Main application areas

| Area | What you can do |
|---|---|
| **File** | Start, open, save, import, and export chats |
| **Models** | Browse and pull recommendations; pull, push, clone, create, delete, and inspect models |
| **Agents** | Create, manage, import, and export agent profiles |
| **Plugins** | Install Python files, manage discovered plugins, and reload plugins |
| **Settings** | Configure endpoints, generation parameters, prompts, themes, shortcuts, and font size |
| **View** | Show/hide dock panels and restore the default panel layout |
| **Developer** | Open logs, console, operations, request, and token views |
| **Help** | Open the Learning Guide, this application's user manual, and About information |

The model toolbar also provides the active model selector. The Models dock shows model metadata when the backend supplies it. The Chat Sessions and System Prompts docks provide quick access to saved conversations and reusable prompts.

## User data and credentials

MyLoAI stores its configuration, application data, and logs in per-user directories selected through the platform's standard directory conventions. The exact paths vary by operating system.

Diagnostics are available under the **Developer → Diagnostics** submenu: **Logs**, **Console**, **Operations**, **Request Viewer**, and **Token Viewer**. Sessions, prompts, agent profiles, Modelfiles, and user plugins are stored beneath the application data directory. Application-data paths are platform-specific.

Provider API keys are stored in the operating system credential store rather than in `config.json`. Do not publish your configuration directory or diagnostic output without checking it for private information.

## Plugins and security

Plugins are Python code executed inside the MyLoAI process. They are not sandboxed. A plugin you enable can act with the permissions of your user account, including accessing files and network resources available to the application.

MyLoAI inspects a plugin's static manifest during discovery without importing the plugin module. Enabling a plugin imports and executes its code. A plugin must be explicitly trusted before it can be enabled. Review the source code before trusting it; the current trust mechanism is based on plugin ID and does not provide code signing or content-hash verification.

See the [Plugin SDK](docs/PLUGIN_SDK.md) for the manifest format, lifecycle, and current extension API.

## Troubleshooting

- **Backend disconnected:** confirm the service is running and that the configured base URL and port are correct.
- **No models listed:** check that the backend is reachable and that it has at least one model available. For Ollama, use **Models → Browse & Pull Models...** to install a recommendation.
- **OpenAI-compatible connection fails:** confirm the server exposes the expected `/models` and `/chat/completions` endpoints under the configured base URL. Include `/v1` if the server requires it.
- **Provider authentication fails:** verify the API key and check that your operating system credential store is available.
- **Model operation fails:** open **Developer → Diagnostics → Operations** for the operation status, then inspect Logs or Console for additional detail.
- **Need to report a problem:** include the MyLoAI version, operating system, provider type, endpoint host (redact private details if necessary), and the failing operation. Never include API keys, passwords, or access tokens.

## Project documentation

- [End-user manual](packaging/USER_MANUAL.md)
- [Launching and installation details](docs/LAUNCHING.md)
- [Production build guide](docs/BUILDING.md)
- [Plugin SDK](docs/PLUGIN_SDK.md)
- [Feature implementation matrix](docs/FEATURE_MATRIX.md) — contributor-facing status reference
- [Changelog](CHANGELOG.md)

The original `GR00T-User-706/locallama-gui` repository is preserved as historical source material. It is not the active MyLoAI Control Center repository.

## License

See [LICENSE](LICENSE).
