# MyLoAI Control Center User Manual

This manual explains how to install, configure, and use the desktop application. It describes the current MyLoAI interface, not the older LocalLlama GUI interface.

## 1. What MyLoAI does

MyLoAI Control Center is a desktop client for local and remote large language model services. It provides:

- Chat with a selected model, including streamed responses
- Model discovery and lifecycle operations
- Provider endpoint configuration
- Saved conversations and reusable system prompts
- Generation parameter controls and presets
- Agent profile management
- Python plugin management
- Application and request diagnostics

MyLoAI does not provide model weights or run an inference server by itself. You need a compatible backend service and at least one model available from that service.

## 2. Install and start a backend

For a local setup, install [Ollama](https://ollama.com/download) and start its service. The default MyLoAI Ollama endpoint is:

```text
http://localhost:11434
```

If you use a remote provider or a different local server, collect its API base URL and any required credentials before configuring MyLoAI.

MyLoAI also supports OpenAI-compatible APIs, including compatible llama.cpp servers. The configured base URL must match the server's API root. Many services use a `/v1` prefix.

## 3. Install and launch MyLoAI

For everyday use, install the native artifact for your operating system from [GitHub Releases](https://github.com/Zencore-ss/myloai/releases), when available:

- Windows: MyLoAI Control Center installer (`.exe`)
- macOS: MyLoAI Control Center disk image (`.dmg`)
- Debian/Ubuntu Linux: amd64 package (`.deb`)
- Portable Linux: AppImage
- Arch Linux: package recipe (`PKGBUILD`)

The Windows, macOS, Debian, and AppImage distributions bundle the application runtime. You do not need to install Python or use pip for those builds. The Arch package uses system Python dependencies.

Launch **MyLoAI Control Center** from your desktop application menu or the installed application command. On Linux, the canonical command is:

```bash
myloai
```

## 4. Complete first-run setup

The first time MyLoAI starts with a new configuration directory, it opens a setup wizard.

1. **Welcome:** review the setup overview.
2. **Hardware check:** MyLoAI reports logical CPU cores and installed system RAM. It recommends a starter model using RAM thresholds. This is a rough recommendation, not a GPU benchmark or a performance guarantee.
3. **Local AI service:** the wizard checks the active provider connection. For the default Ollama profile, it checks `localhost:11434`. Choose a starter model and leave the pull option enabled if you want MyLoAI to download it when Ollama is reachable.
4. **Ready:** finish setup. When the service is connected and model pulling is selected, MyLoAI pulls the chosen model and displays progress in the Operations diagnostics.

If the connection check fails, setup still saves the selected default model and provider settings. Install or start the backend, then open **Models → Browse & Pull Models...** to pull a model later.

A failed model pull does not mean setup configuration was discarded. The application reports the pull error and leaves the selected model configured.

When reporting a problem, include the MyLoAI version, operating system, provider type, and a concise description of the failing operation. Do not include passwords, API keys, tokens, or other private credentials.

## MCP servers

Open **MCP > MCP Servers...** to add an MCP server by command and arguments (for example `npx -y <server-package>`), enable it, and test the connection. Enabled servers start automatically with the app; their tools appear under **MCP > List MCP Tools** and are offered to the model during chat when tools are available.

## Skills

**Skills > Skills Builder...** manages skills — reusable instruction bundles stored as `SKILL.md`. **Skills > Apply Skill to Chat...** (or double-click in the Skills panel) applies a skill's instructions as the chat's system prompt.

## Learning guide

**Help > What is all this? (Learning Guide)** explains every part of the application in plain language.
## 5. Configure or change a provider

Open **Settings → API Endpoints**.

Each row is a provider profile with these fields:

| Field | Meaning |
|---|---|
| Name | A label for the provider profile |
| Type | `ollama`, `openai`, or `llama.cpp` |
| Base URL | The API root used by the provider |
| API Key | Credential required by some remote services |
| Enabled | Whether the profile is enabled |

The default local Ollama profile uses `http://localhost:11434`.

For an OpenAI-compatible service, configure the base URL expected by that server. For example, if its endpoints are `/v1/models` and `/v1/chat/completions`, use a base URL ending in `/v1`.

Save the endpoint settings. MyLoAI selects the first configured profile after saving the endpoint list. Select an available model from the model selector in the toolbar after the provider refreshes.

API keys are saved through the operating system credential store. They are not written into `config.json`. If the credential store is unavailable, MyLoAI may be unable to save or retrieve a provider key.

## 6. Select and manage models

The model selector in the toolbar chooses the model used by the current chat.

### Browse recommended models

Open **Models → Browse & Pull Models...**.

- The search field filters the curated list.
- Select a model and choose **Pull Selected** to download it through the active provider.
- Choose **Open Ollama Model Library** to browse the broader Ollama catalog.

The curated list currently includes small general-purpose, vision-capable, 7B general-purpose, reasoning, and coding-oriented recommendations. Model availability and compatibility depend on the backend.

### Other model operations

The **Models** menu provides:

- **Pull:** enter a model name to download from the active backend.
- **Push:** enter a model name to push through the active backend.
- **Clone:** choose a source model and enter a destination name.
- **Create:** open the Modelfile editor and build a model through the backend.
- **Delete:** delete the selected model after a confirmation prompt. Deletion cannot be undone.
- **Modelfiles:** create, open, edit, validate, preview, save, duplicate, and build Modelfiles.
- **Templates:** inspect the selected model's template information.

Some operations are backend-specific. A remote OpenAI-compatible provider may support chat and model listing but not Ollama model-management operations. The backend must implement the requested operation.

## 7. Chat

A new chat opens as a tab. Enter a message in the composer and choose **Send**, or press **Ctrl+Enter**.

The chat controls include:

- **Stream:** show response output as it arrives. Streaming is enabled by default.
- **Stop:** stop the active generation.
- **Retry:** retry the previous user request.
- **Regenerate:** generate a replacement for the latest assistant response.
- **Copy Last:** copy the latest visible assistant response.
- **Edit Message / Delete Message:** modify or remove a visible message.

The model selector in the toolbar determines which model handles the next request. The application status bar reports provider/model connection and generation status.

## 8. Save, open, import, and export conversations

Use the **File** menu:

- **New Chat:** open a new conversation tab.
- **Open Chat:** open a saved chat file.
- **Save:** save the current conversation in MyLoAI's session storage.
- **Save As:** save the current conversation to a location you choose.
- **Import:** import a chat file into the application.
- **Export:** export the current conversation as Markdown, JSON, or plain text.
- **Exit:** close the application.

The **Chat Sessions** dock lists saved sessions. Double-click a session to open it. If the dock is hidden, use **View → Toggle Panels** to show the dock panels.

## 9. System prompts

The **System Prompts** dock lists saved prompts. Select a prompt to apply it to the current chat.

Open **Settings → Prompt Manager** to create, edit, delete, import, or export prompts. Updating a prompt retains prior content in its version history.

Use **Settings → Default System Prompt** to change the default prompt applied to new chats. This is separate from selecting a saved prompt for the current conversation.

## 10. Generation parameters

Open **Settings → AI Model Settings...**.

The parameter dialog exposes generation controls such as temperature, top-k, top-p, minimum-p, repetition penalty, output token limit, seed, context size, batch size, GPU layer count, stop strings, and reasoning mode.

- **normal** sends no reasoning-mode flag.
- **thinking** requests the Ollama `think=true` field. Support depends on the selected backend/model.

The dialog also supports saving and loading named parameter presets. Parameter meanings and supported ranges can vary by backend and model; changing a value does not guarantee that every provider honors it.

## 11. Agent profiles

Open **Agents → Create** or **Agents → Manage** to create or edit agent profiles. Profiles can also be imported and exported as JSON.

The agent selector in the toolbar applies a profile to the current chat session. A profile can configure the model, a linked saved system prompt, and the reasoning mode. The selected profile is associated with the session and used during generation; the `no_tools` execution policy disables tool use. A profile is chat configuration, not an autonomous background agent.

## 12. Plugins

Plugins are optional Python files. They run inside the MyLoAI process and are not sandboxed.

- Use **Plugins → Install** to copy a Python plugin file into the user plugin directory.
- Use **Plugins → Plugin Manager** to inspect discovered plugins. The manager provides editable **Trusted** and **Enabled** columns; set them as needed and click **Apply Enable/Trust**.
- Use **Plugins → Reload** to reload plugins that are already enabled.

A plugin must have a valid manifest and be explicitly trusted before it can be enabled. Trusting and enabling are separate actions in the Plugin Manager: set **Trusted** to `true`, set **Enabled** to `true` if the plugin should run, and click **Apply Enable/Trust**.

Do not install or trust code you have not reviewed. An enabled plugin can access files, network resources, and other capabilities available to your user account.

See the [Plugin SDK](../docs/PLUGIN_SDK.md) for the exact manifest format, lifecycle, extension points, and trust procedure.

## 13. Panels, appearance, and shortcuts

The application uses dockable panels, including Models, Chat Sessions, System Prompts, Diagnostics, Request Viewer, and Token/Response Viewer.

- **View → Toggle Panels:** show or hide dock panels.
- **View → Reset Layout:** restore the default panel layout.
- **Settings → Theme...**: choose MyLoAI Dark or System.
- **Settings → Increase Font Size / Decrease Font Size / Reset Font Size:** adjust the interface text size.

Keyboard shortcuts:

| Shortcut | Action |
|---|---|
| Ctrl+N | New chat |
| Ctrl+O | Open chat |
| Ctrl+S | Save current chat |
| Ctrl+Q | Exit |
| Ctrl+Enter | Send message |
| Ctrl++ | Increase font size |
| Ctrl+- | Decrease font size |
| Ctrl+0 | Reset font size |
| Ctrl+Mouse Wheel | Adjust font size |

## 14. Diagnostics and troubleshooting

The **Developer → Diagnostics** submenu contains:

- **Logs:** structured application log records.
- **Console:** captured standard output and error output.
- **Operations:** model-operation lifecycle and progress/status history.
- **Request Viewer:** a redacted representation of the most recent outbound request. The app-internal system prompt is redacted.
- **Token Viewer:** streamed response output for the active generation.


Common checks:

| Symptom | What to check |
|---|---|
| Provider shows disconnected | Confirm the service is running, then verify the base URL and port in API Endpoints. |
| No models appear | Confirm the provider is reachable and has models available. |
| Chat request fails | Verify the selected model, provider endpoint, credentials, and provider logs. |
| OpenAI-compatible server returns 404 | Check whether the base URL needs a `/v1` suffix. |
| Model pull/push/create fails | Check whether the selected backend supports that operation and inspect Operations and Logs. |
| Plugin does not appear | Confirm it is a `.py` file in the user plugin directory and that its manifest is valid. |
| Plugin cannot be enabled | In the Plugin Manager, set its **Trusted** and **Enabled** values appropriately and click **Apply Enable/Trust**. If enablement fails, inspect the displayed error and the application logs. |

When requesting support, include the application version, operating system, provider type, and the operation that failed. Remove private hostnames, usernames, and other identifying details as needed. Never send API keys, passwords, or access tokens.

## 15. Configuration, data, and credentials

MyLoAI uses platform-specific per-user directories for configuration, application data, and logs. The exact locations differ between operating systems.

Application-data, configuration, and log paths are platform-specific.

The configuration file is named `config.json`. It stores provider profiles, generation settings, plugin trust/enablement state, and interface settings. Provider API keys are stored separately through the operating system credential store and are excluded from the JSON file.

Application data includes saved sessions, prompts, agent profiles, Modelfiles, and user plugins. Back up the relevant MyLoAI configuration and data directories before manually changing or removing them.

## 16. Updating and uninstalling

For a native installation, install a newer release using the package or installer for your operating system. Follow the release notes for any version-specific migration or compatibility notes.

Uninstall MyLoAI using the operating system's normal application removal mechanism. Application files and per-user data are separate. Identify the platform-specific MyLoAI application-data directory, and back up anything you want to preserve before manually deleting application data.

## Related documentation

- [Plugin SDK](../docs/PLUGIN_SDK.md)
- [Launching and installation details](../docs/LAUNCHING.md)
- [Production build guide](../docs/BUILDING.md)
