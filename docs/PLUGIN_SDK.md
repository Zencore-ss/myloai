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

The manifest must be a Python literal dictionary assigned directly in the `Plugin` class body. Literal values such as strings, numbers, lists, and dictionaries are suitable. Do not construct the manifest by calling a function, reading a file, or referencing a variable. MyLoAI parses the source with Python's AST during discovery; a dynamic manifest is rejected.

The manifest ID must remain the same between discovery and plugin activation.

## 2. Where plugins are discovered

MyLoAI searches for Python files in the user plugin directory. Use **Help → Diagnostics** to display the active application data path; the user plugin directory is the `plugins` subdirectory beneath that data directory.

The repository's `plugins/` directory is scanned only when `developer_mode` is enabled in the active `config.json`. This is intended for local development and testing, not normal end-user installation.

## 3. Install, trust, and enable

### Install a plugin file

1. Obtain the plugin's `.py` file.
2. Review its source code and dependencies.
3. In MyLoAI, choose **Plugins → Install** and select the file. MyLoAI copies it into the user plugin directory.
4. Open **Plugins → Plugin Manager** to confirm that it is discovered and that its manifest is valid.

Installing or discovering a plugin does not execute its module.

### Trust the plugin

A plugin must be trusted before it can be enabled. The current Plugin Manager dialog does **not** include a trust-approval control. Trust is stored in the `trusted_plugins` array in the active `config.json`.

To trust a plugin:

1. Open **Help → Diagnostics** and note the exact configuration file path.
2. Close MyLoAI before editing the file.
3. Back up `config.json`.
4. Open `config.json` and add the plugin's exact manifest ID to the `trusted_plugins` array. Preserve any IDs already present.

For example, if the plugin manifest contains `"id": "hello_panel"`, the relevant configuration is:

```json
{
  "trusted_plugins": [
    "hello_panel"
  ]
}
```

This is an example of the relevant setting, not a replacement for the rest of your configuration file.

5. Save the file and restart MyLoAI.
6. Open **Plugins → Plugin Manager**, set the plugin's Enabled value to `true`, and choose **Apply Enable/Disable**.

To disable a plugin, set its Enabled value to `false` and apply the change. **Plugins → Reload** reloads plugins that are already enabled.

Trust is recorded by plugin ID. It is not a signature or code-integrity check. If a plugin file is replaced or updated while keeping the same ID, review the new source again before allowing it to run.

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
| `context.memory_providers` | Reserved dictionary; no dedicated registration helper is currently provided |

### Methods

```python
context.register_tool(name, callable_)
context.register_command(name, callable_)
context.register_chat_interceptor(callable_)
context.add_panel(title, widget, area=None)
```

- **register_tool:** stores a callable under the supplied name in the shared plugin context.
- **register_command:** stores a callable under the supplied name in the shared plugin context.
- **register_chat_interceptor:** adds a callable to the outbound chat-message interceptor chain. The callable receives the message list and must return the message list to be sent.
- **add_panel:** adds a PySide6 widget as a dockable panel in the main window. The optional `area` argument is a Qt dock-widget area.

The active chat path invokes registered chat interceptors before sending a request. The context also exposes tool and command registries, but a complete user-facing command/tool execution framework is not part of the current documented application contract. The `memory_providers` dictionary is only an exposed storage point; it does not currently have a dedicated registration or integration API.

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
- Trust is ID-based, not cryptographic.
- MyLoAI does not currently provide code signing or hash pinning.
- Discovery avoids importing plugin code, but activation executes it.
- The Plugin Manager currently has no trust-approval UI; trust must be added to `trusted_plugins` in `config.json`.
- The context's tool and command registries are extension points, not a complete end-user automation interface.
- Memory providers have no dedicated registration helper or integrated lifecycle.

Only install plugins from sources you trust. Read the complete source before adding its ID to `trusted_plugins`. Treat plugin updates as new code that needs review, even if the plugin ID is unchanged.

## 9. Development reference

- **Tools**: callable utilities agents and workflows can invoke via `context.register_tool(name, callable)`.
- **Commands**: UI or automation commands via `context.register_command(name, callable)`.
- **Chat interceptors**: receive and return the outbound `ChatMessage` list before a request is sent via `context.register_chat_interceptor(callable)`.
- **UI extensions**: add custom PySide6 panels with `context.add_panel(title, widget, area=None)`.
- **Memory providers**: custom memory backends via `context.register_memory_provider(name, provider)`.
- **Backend integrations**: provide command/tool wrappers around additional services.
The repository includes an example plugin at `plugins/sample_plugin.py`. Repository plugins are discovered only when `developer_mode` is enabled in the active configuration.

For changes to plugin behavior, update the plugin lifecycle tests and the feature contract in `docs/FEATURE_MATRIX.md`.
