## [Unreleased]

## [3.1.0]

### Features

- add plugin signing script (af32355d)
- show signature status in Plugin Manager (f705e654)
- add keys_dir to AppPaths (054ab2f2)
- enforce plugin signatures in PluginManager (b9a2c9d0)
- add PGP plugin signature verification core (6a441309)
- add tool-calling example plugin (8a90ae15)
- MCP support, skills + skills builder, real menus, framework-agnostic core (2.2.0) (f72de862)
- finish plugin SDK and wire agents into chat (4d44ba27)

### Fixes

- shim removed stdlib imghdr so pgpy imports on Python 3.13 (6210c7c8)
- retry hdiutil create in macOS DMG build (986fb8d0)
- correct PyInstaller spec ROOT_DIR; install project in Linux packaging job (d216dfa8)
- updated stale documentstion to matxh reality (8fe63955)
- align controller tests with port-based design; install wheel before packaging validation (2eccd9cb)

### Documentation

- changelog entry for Python 3.13 imghdr fix (24702397)
- changelog entry for keyring packaging (aa422f28)
- note keyring ships in all build formats (c3dc250d)
- changelog entries for plugin tools and signing (fca9c72f)
- record plugin signature verification feature (abb74e34)
- document plugin PGP signature layer (8e1cd9c2)
- document bundled signing keys directory (4dfc3e18)
- correct settings navigation, menu labels, and diagnostics in USER_MANUAL.md (2d992df7)
- correct Plugin Manager workflow, memory providers, and limitations in PLUGIN_SDK.md (4ba255b3)
- fix Plugin SDK navigation and remove orphaned block in LAUNCHING.md (98df48dd)
- correct README repository, agent-profile, and diagnostics references (262c25a8)
- document one-commit-per-file and conventional commit rules in AGENTS.md (d8e3ecc6)
- AGENTS.md reflects the SemVer Forge workflow; revert local version edits (8cdddb1a)

### Maintenance

- regression-test signing with stdlib imghdr absent (61749400)
- assert bundled keys dir resolves in source checkout (b2dde5a0)
- make bundled keys dir a package (9d975cea)
- ship plugin keys dir as package data in wheels (3573010a)
- bundle plugin signing keys in PyInstaller datas (07c95f1d)
- include keys_dir in fake paths (ef852763)
- include keys_dir in fake paths (b3d87496)
- include keys_dir in fake paths (0ffb61a6)
- include keys_dir in fake paths (27071553)
- include keys_dir in fake plugin config (64003609)
- cover plugin signature verification (aec9d13a)
- add PGPy to requirements (6263078b)
- add PGPy dependency (3b81c647)
- cover tool-calling example plugin (3aa9b540)
- purge all legacy locallama references and repair legacy CI workflows (68c09499)


### Added
- **MCP (Model Context Protocol) support**: manage stdio MCP servers (MCP > MCP Servers...), auto-start enabled servers, discover their tools, and let chats use them — tools are sent in chat payloads and tool calls are executed through a tool registry in a bounded loop (`core/mcp.py`, `core/tools.py`).
- **Skills**: skills are `SKILL.md` bundles managed in Skills > Skills Builder... and applied to a chat as its system prompt from the Skills menu or Skills dock (`SkillManager`).
- **Learning guide**: Help > "What is all this? (Learning Guide)" opens a bundled plain-language explanation of providers, models, agents, skills, plugins, MCP, parameters, and diagnostics (`docs/LEARNING_GUIDE.md`, bundled in frozen builds).
- New MCP and Skills menus; Skills dock panel; toolbar Agent dropdown.
- Added a tool-calling example plugin at `plugins/tool_calling_plugin.py` that registers model-callable tools (`calculator`, `text_stats`, `current_time`, `slugify`) via `context.register_tool`; covered by `tests/test_tool_calling_plugin.py`.
- **Plugin PGP signature verification**: plugins can carry an embedded `_PGP_SIGNATURE` block verified against a trusted keyring (bundled `src/myloai/plugins/keys/*.asc` plus user-imported `<data dir>/keys/*.asc`). Manifests may set `requires_signature: true` to demand a valid signature; invalid signatures always block install/enable, while unsigned plugins keep ID-based trust. The Plugin Manager shows a Signature column, and `scripts/sign_plugin.py` signs plugins for maintainers (`core/plugin_signing.py`, `tests/test_plugin_signing.py`; new `PGPy` dependency).
- The bundled plugin-signing keyring now ships in every build format: explicit PyInstaller datas entry in `packaging/pyinstaller/myloai.spec` (covers the AppImage, deb, PKGBUILD/makepkg, Windows, and macOS builds, which all use that spec) and setuptools package-data in `pyproject.toml` for pip installs.

### Fixed
- Python 3.13 compatibility for plugin signing: PGPy 0.6.0 imports the stdlib `imghdr` module removed in 3.13 (PEP 594), which broke `import myloai` on 3.13; `core/plugin_signing.py` now registers a minimal `imghdr` stand-in when the real module is absent, with a regression test that simulates its removal.
## [3.0.0]

### Breaking Changes

- establish src/myloai package layout and repair migration breakage (7fe10f27)

### Fixes

- complete MyLoAI namespace and packaging cleanup (52857542)

### Documentation

- remove obsolete source launcher references (c33eb72d)

### Maintenance

- added the missing .github directory from the legacy repo (e8cda7a9)
- housekeeping (70852eb9)
- house keeping, version bump (c3a30a86)


### Changed
- **Menus are now built correctly in one place**: `MainWindow._build_menus()` owns the full menu structure and `ui/production_fixes.py` (the runtime patch layer) is deleted. Fixed in the base build: Settings "Model Settings" miswiring (now "AI Model Settings..."), fake Agents Import/Export, Developer "Request Inspector" being dropped, "Layout Presets" renamed to "Reset Layout", persisted Theme chooser, versioned About, and bundled-document paths that work in source and frozen builds.
- GUI framework boundary: `core/`, `backends/`, and `ui/controllers/` no longer import PySide6 — controllers use window `Protocol` ports; enforced by `tests/test_architecture.py`. PySide6 remains the default UI adapter under `ui/`.
- Config schema bumped to 3 with automatic migration adding `mcp_servers`.

### Fixed
- Zero remaining references to the former legacy `locallama` identity anywhere in the repo; repository URLs normalized to `Zencore-ss/myloai`.
- Legacy CI repaired: `active-ci.yml` now targets `src/**`; `release-packaging.yml` asserts the `myloai` distribution identity and wheel payload instead of the removed legacy name (it was failing on every PR).

### Documentation
- `docs/MENU_MAP.md` rewritten as a per-item intended-vs-current contract; `docs/ARCHITECTURE.md` documents the UI-adapter boundary; `docs/CONFIG_SCHEMA.md` documents schema v3; `docs/FEATURE_MATRIX.md` records MCP, Skills, menus, and the learning guide; `docs/LEARNING_GUIDE.md` added and bundled into PyInstaller/packaging payloads.

### Added
- Agent picker in the main toolbar: selecting an agent applies its model, linked system prompt, and reasoning mode to the current chat; new chats inherit the selected agent, opened sessions restore their agent, and `ChatSession` persists `agent_id`.
- Agent Builder can now link an agent to a stored system prompt (`system_prompt_id`).
- Plugin SDK: `PluginContext.register_memory_provider()` helper; plugin tools, commands, chat interceptors, memory providers, and UI panels are tracked per plugin and removed on disable/reload, with rollback on failed activation.
- Plugin Manager dialog exposes trust/untrust and uninstall; Plugins > Install validates the static manifest before copying a plugin file.
- Tests for agent application, plugin registration cleanup, failed-activation rollback, and install validation.

### Fixed
- Plugin modules were imported under the obsolete legacy name prefix; now `myloai_user_plugin_`.
- Sample plugin referenced a nonexistent `main_window.terminal` attribute; it now uses the diagnostics `console_view`.

### Documentation
- Updated the Plugin SDK guide for memory providers, lifecycle cleanup, and install validation.
- Feature matrix now records agent execution integration and plugin install as implemented.

## [Unreleased]

### Changed
- Broke the former `legacy_pkg` Python namespace and established the conventional `src/myloai/` source-package layout.
- Updated the application, tests, console entry point, PyInstaller specification, Linux launchers, and packaging metadata to use the `myloai` Python namespace and active `Zencore-ss/myloai` repository.
- Replaced the old generated-icon build step with the canonical MyLoAI artwork assets and organized the brand-board reference under `docs/branding/`.
- Removed the duplicate production window-title override from `production_fixes.py`; the main window now owns its canonical title directly.
- Synchronized runtime version metadata with the project version `2.0.0`.

### Fixed
- Repaired imports and test monkeypatch targets broken by the intentional source-directory rename to `src/`.
- Repaired the PyInstaller source path and package discovery for the new `src/myloai/` layout.
- Repaired development launcher and desktop-entry installation paths that still targeted the removed legacy launcher/desktop-entry contract.
- Updated runtime application identity and log filename from the obsolete legacy identity to MyLoAI.

### Migration Status
- The previous `legacy-repo` repository and `legacy_pkg` namespace are historical only. The active repository is `Zencore-ss/myloai`.
- No user-data compatibility migration is being maintained during this development reset. Existing local configuration/data paths are intentionally outside the current compatibility contract.

## [1.2.12] - 2026-09-24

### Fixed
- Restored the active `PromptManagerDialog` entry point from the MainWindow so the implemented prompt-management workflow is reachable.
- Added Prompt Manager access to the main toolbar and Settings menu, and refresh the System Prompts dock after prompt-management changes.
- Preserved unused MainWindow UI imports as commented placeholders instead of deleting them while the GUI remains untested.
- Restored the original user chat-role accent color `#a3be8c`.

### Documentation
- Kept Prompt Manager functionality aligned with the existing feature matrix and QA expectations.

## [Unreleased]

### Documentation
- Added project-specific standards for the MyLoAI desktop application, provider behavior, configuration, plugins, user documentation, and supported package formats.

## [1.2.11] - 2026-09-24

### Fixed
- Fixed light/system theme chat output so message blocks use the active Qt palette instead of a hard-coded dark background.
- Fixed the production packaging workflow so distribution validation derives the expected version from `pyproject.toml` instead of a stale hard-coded release value.
- Synchronized Linux Arch packaging, Linux man-page metadata, Windows installer fallback metadata, and the Linux packaging bundle manifest to `1.2.11`.
- Excluded `archive/**` from routine Ruff validation so historical code cannot fail active CI.

### Documentation
- Updated the versioning policy to require unified application version metadata across packaging and release validation.
- Resolved the documented production-packaging audit findings and updated the known-bugs tracker.

## [1.2.10] - 2026-09-22

### Fixed
- Fixed the first-run setup wizard syntax error so the backend connection callback is valid Python.
- Made the About dialog display the canonical application version.
- Fixed source-tree Plugin SDK documentation lookup while preserving the frozen-package documentation path.

### Documentation
- Recorded the verified fixes for the active code audit findings and the remaining authorization-required light-theme issue.
- Marked stale Diagnostics and Model Settings findings as fixed after verification against the current production menu wiring.

## [1.2.9] - 2026-09-21

### Fixed
- Restored valid `from __future__ import annotations` syntax in the Ollama and OpenAI-compatible backend modules so the active backend package can be parsed and imported.
- Synchronized the release-packaging workflow and platform packaging version references with application version `1.2.9`.

### Documentation
- Recorded the active production-packaging audit findings and their verification requirements.

## [1.2.8] - 2026-09-20

### Fixed
- Validated and normalized chat message roles/content before sending requests to Ollama or OpenAI-compatible backends.
- Added server response details to chat HTTP errors so a `400 Bad Request` now exposes the backend's actual error message instead of only the status code.
- Added regression tests for user prompt serialization, empty requests, and invalid message roles.

## [1.2.7] - 2026-09-20

### Documentation
- Corrected Markdown escaping in the production build guide so the documented commands and paths render correctly.

## [1.2.6] - 2026-09-20

### Fixed
- Corrected shell variable expansion in the canonical Linux production build script so it executes correctly under Bash.

## [1.2.5] - 2026-09-20

### Fixed
- Tracked the first-run setup connectivity worker in the main window worker registry so closing the application cannot destroy the wizard's active thread.

## [1.2.4] - 2026-09-20

### Fixed
- Made asynchronous worker cancellation interrupt the active asyncio task instead of waiting indefinitely for a network operation to return during application shutdown.

## [1.2.3] - 2026-09-20

### Fixed
- Added an offline AppImage build path that accepts a locally supplied AppImage runtime through `APPIMAGERUNTIME`.

### Documentation
- Documented the complete Linux production build prerequisites and offline AppImage runtime requirement.

## [1.2.2] - 2026-09-20

### Fixed
- Included keyring backend modules and package metadata in PyInstaller bundles so credential-store discovery is preserved in frozen builds.
- Synchronized the Windows installer fallback version and Linux man-page version with the application version.
- Clarified that the Arch package recipe uses system Python dependencies while the Debian, AppImage, Windows, and macOS artifacts bundle the runtime.

### Documentation
- Added a canonical Linux production build path and explicit build prerequisites for the generated `.deb` and AppImage artifacts.

## [1.2.1] - 2026-09-20

### Changed