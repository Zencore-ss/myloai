# MyLoAI Control Center Plugin SDK

This document describes the plugin interface currently implemented by MyLoAI Control Center. Plugins are Python modules loaded into the application process. They are powerful extension code, not isolated or sandboxed add-ons.

## 1. Plugin file and class

A plugin is a Python `.py` file containing a class named `Plugin`. The class must define a static literal dictionary named `manifest`, plus `activate(context)` and `deactivate()` methods.

Minimal example:

```python
from PySide6.QtWidgets import QLabel


class Plugin:
    manifest = {
        "id": "hello_panel",
        "name": "Hello Panel",
        "version": "1.0.0",
        "description": "Adds a small panel to MyLoAI.",
    }

    def activate(self, context):
        context.add_panel("Hello", QLabel("Hello from MyLoAI"))

    def deactivate(self):
        pass
```

The required manifest keys are:

| Key | Required | Purpose |
|---|---|---|
| `id` | Yes | Stable plugin identifier used for enablement and trust |
| `name` | Yes | Human-readable plugin name |
| `version` | Yes | Plugin version string |
| `description` | No | Optional description |
| `requires_signature` | No | Optional boolean. When `true`, the plugin must carry a valid embedded PGP signature from a trusted key before it can be installed or enabled |

The manifest must be a Python literal dictionary assigned directly in the `Plugin` class body. Literal values such as strings, numbers, lists, and dictionaries are suitable. Do not construct the manifest by calling a function, reading a file, or referencing a variable. MyLoAI parses the source with Python's AST during discovery; a dynamic manifest is rejected.

The manifest ID must remain the same between discovery and plugin activation.

## 2. Where plugins are discovered

MyLoAI searches for Python files in the user plugin directory. The application-data directory is platform-specific; the user plugin directory is the `plugins` subdirectory beneath that data directory.

The repository's `plugins/` directory is scanned only when `developer_mode` is enabled in the active `config.json`. This is intended for local development and testing, not normal end-user installation.

## 3. Install, trust, and enable

### Install a plugin file

1. Obtain the plugin's `.py` file.
2. Review its source code and dependencies.
3. In MyLoAI, choose **Plugins → Install** and select the file. MyLoAI copies it into the user plugin directory.
4. Open **Plugins → Plugin Manager** to confirm that it is discovered and that its manifest is valid.

Installing or discovering a plugin does not execute its module.

### Trust and enable the plugin

A plugin must be trusted before it can be enabled, but a plugin can be trusted without being enabled. The Plugin Manager provides editable **Trusted** and **Enabled** columns.

To trust and enable a plugin:

1. Open **Plugins → Plugin Manager**.
2. Set the plugin's **Trusted** value to `true`.
3. Set its **Enabled** value to `true` if the plugin should be enabled.
4. Click **Apply Enable/Trust**.

To disable a plugin, set its Enabled value to `false` and click **Apply Enable/Trust**. **Plugins → Reload** reloads plugins that are already enabled.

Trust is recorded by plugin ID. If a plugin file is replaced or updated while keeping the same ID, review the new source again before allowing it to run.

### Plugin signatures (PGP)

MyLoAI can cryptographically verify plugins with an embedded PGP signature. A signed plugin carries a module-level statement:

```python
_PGP_SIGNATURE = """-----BEGIN PGP SIGNATURE-----
...
-----END PGP SIGNATURE-----
"""
```

The signed payload is the plugin source with that statement removed (trailing newlines normalized). MyLoAI verifies the detached signature against a trusted keyring built from:

- the bundled vendor keyring at `src/myloai/plugins/keys/*.asc` (shipped inside every packaged build via the PyInstaller datas and inside pip-installed wheels via setuptools package-data), and
- user-imported public keys at `<data dir>/keys/*.asc`.

Enforcement rules, checked during discovery, **Plugins → Install**, and enable:

- A plugin whose manifest sets `"requires_signature": true` must verify against a trusted key, otherwise install/enable is blocked. First-party plugins should set this.
- A plugin that carries a signature which does not verify is always blocked.
- Unsigned plugins without `requires_signature` keep working under ID-based trust, at the user's own risk. The Plugin Manager shows a **Signature** column (`valid (<fingerprint>)`, `invalid`, or `unsigned`).

Maintainers sign plugins with `scripts/sign_plugin.py` (reads the private key from `--key` or `$MYLOAI_PLUGIN_SIGNING_KEY`; the key is never written by the tool). Never commit private keys.

## 4. Lifecycle

The implemented lifecycle is:

1. **Discovery:** MyLoAI reads the static manifest without importing the plugin module.
2. **Validation:** the manifest must be a dictionary containing non-empty `id`, `name`, and `version` values.
3. **Trust check:** the plugin ID must be present in `trusted_plugins`.
4. **Import and activation:** MyLoAI imports the module, instantiates `Plugin`, verifies the runtime manifest ID, and calls `activate(context)`.
5. **Disable:** MyLoAI calls `deactivate()` and persists the disabled state.
6. **Reload:** MyLoAI disables currently loaded plugins and attempts to load the enabled plugins again.

Invalid manifests and common plugin load/activation failures are isolated so that one plugin does not normally prevent the application from starting.

Implement `deactivate()` to release resources owned by your plugin, disconnect signals, stop workers, and clean up external resources. MyLoAI does not provide a general plugin sandbox or automatic cleanup of every resource a plugin creates.

## 5. Plugin context API

The current `PluginContext` exposes the following attributes and methods.

### Attributes

| Attribute | Description |
|---|---|
| `context.main_window` | The active MyLoAI main window |
| `context.config` | The active application configuration object |
| `context.tools` | Dictionary populated by `register_tool` |
| `context.commands` | Dictionary populated by `register_command` |
| `context.chat_interceptors` | Ordered list populated by `register_chat_interceptor` |
| `context.memory_providers` | Dictionary populated by `register_memory_provider` |

### Methods

```python
context.register_tool(name, callable_)
context.register_command(name, callable_)
context.register_chat_interceptor(callable_)
context.register_memory_provider(name, provider)
context.add_panel(title, widget, area=None)
```

- **register_tool:** stores a callable under the supplied name in the shared plugin context.
- **register_command:** stores a callable under the supplied name in the shared plugin context.
- **register_chat_interceptor:** adds a callable to the outbound chat-message interceptor chain. The callable receives the message list and must return the message list to be sent.
- **add_panel:** adds a PySide6 widget as a dockable panel in the main window. The optional `area` argument is a Qt dock-widget area.
- **register_memory_provider:** registers a named provider in `context.memory_providers` and tracks it as a plugin registration. MyLoAI does not provide a built-in memory retrieval or persistence pipeline.

The active chat path invokes registered chat interceptors before sending a request. The context also exposes tool and command registries, but a complete user-facing command/tool execution framework is not part of the current documented application contract. Memory providers registered through `register_memory_provider` are stored in `context.memory_providers` and tracked as plugin registrations; MyLoAI does not provide a built-in memory retrieval or persistence pipeline.

## 6. Example: chat interceptor

```python
class Plugin:
    manifest = {
        "id": "message_audit",
        "name": "Message Audit",
        "version": "1.0.0",
    }

    def activate(self, context):
        context.register_tool("tool_name", lambda text: text)
        context.register_command("command_name", lambda: None)
        context.register_chat_interceptor(lambda messages: messages)
        context.register_memory_provider("memory_name", lambda: {})
        context.add_panel("Panel title", some_qwidget)
        self.context = context
        context.register_chat_interceptor(self.inspect_messages)

    def inspect_messages(self, messages):
        # Inspect or transform the outbound message list.
        # Return the list that MyLoAI should send.
        return messages

    def deactivate(self):
        # Release plugin-owned resources here.
        self.context = None
```

## Installation and lifecycle

Plugins > Install validates the static manifest and only then copies the file into the user plugin directory. Discovery never imports plugin code. Enabling requires the plugin ID to be present in `trusted_plugins`; the Plugin Manager dialog exposes trust, enable/disable, reload, and uninstall. Everything a plugin registers during `activate()` is tracked per plugin ID and removed again on `disable()` or `reload()`, and a failed `activate()` rolls back its partial registrations.

## Manifest validation
Interceptors run in registration order. They receive the outbound message list, including the conversation messages prepared by MyLoAI. Do not log or transmit private conversation content without the user's explicit knowledge and consent.

## 7. Example: Qt panel

```python
from PySide6.QtWidgets import QLabel


class Plugin:
    manifest = {
        "id": "status_panel",
        "name": "Status Panel",
        "version": "1.0.0",
    }

    def activate(self, context):
        self.context = context
        self.label = QLabel("Plugin is active")
        context.add_panel("Plugin Status", self.label)

    def deactivate(self):
        self.label = None
        self.context = None
```

Panels are normal Qt widgets. Keep long-running work off the GUI thread. Use appropriate worker/thread or asynchronous patterns for network calls and other slow operations.

## 8. Security model and limitations

A trusted plugin executes arbitrary Python in the same process as MyLoAI. It can potentially:

- Read, modify, or delete files accessible to the current user.
- Make network connections and transmit data.
- Read or alter chat messages through an interceptor.
- Access provider configuration and other application objects exposed through the context.
- Start subprocesses or perform other actions permitted to the user account.

Important limitations:

- Plugins are not sandboxed.
- Base trust is ID-based, not cryptographic; plugins can additionally prove origin with an embedded PGP signature verified against the trusted keyring (see "Plugin signatures (PGP)").
- Signature verification covers the plugin source only; it is not a sandbox or permission system.
- Discovery avoids importing plugin code, but activation executes it.
- Trust and enablement are managed in the Plugin Manager through the **Trusted** and **Enabled** columns and the **Apply Enable/Trust** button.
- The context's tool and command registries are extension points, not a complete end-user automation interface.
- Memory providers can be registered and tracked via `context.register_memory_provider`, but MyLoAI does not provide a built-in memory retrieval or persistence pipeline.

Only install plugins from sources you trust. Read the complete source before adding its ID to `trusted_plugins`. Treat plugin updates as new code that needs review, even if the plugin ID is unchanged.

## 9. Development reference

- **Tools**: callable utilities agents and workflows can invoke via `context.register_tool(name, callable)`.
- **Commands**: UI or automation commands via `context.register_command(name, callable)`.
- **Chat interceptors**: receive and return the outbound `ChatMessage` list before a request is sent via `context.register_chat_interceptor(callable)`.
- **UI extensions**: add custom PySide6 panels with `context.add_panel(title, widget, area=None)`.
- **Memory providers**: custom memory backends via `context.register_memory_provider(name, provider)`.
- **Backend integrations**: provide command/tool wrappers around additional services.
The repository includes example plugins at `plugins/sample_plugin.py` and `plugins/tool_calling_plugin.py` (the latter demonstrates model-callable tools registered with `context.register_tool`). Repository plugins are discovered only when `developer_mode` is enabled in the active configuration.

For changes to plugin behavior, update the plugin lifecycle tests and the feature contract in `docs/FEATURE_MATRIX.md`.
