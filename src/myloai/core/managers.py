from __future__ import annotations

import ast
import importlib.util
import json
import shutil
from dataclasses import asdict
from pathlib import Path
from types import ModuleType
from typing import Any, Protocol

from myloai.core.config import AppConfig
from myloai.core.domain import (
    AgentProfile,
    ChatMessage,
    ChatSession,
    PromptRecord,
    SkillRecord,
    now_iso,
)
from myloai.core.plugin_signing import (
    SIGNATURE_STATUS_VALID,
    bundled_keys_dir,
    load_trusted_keys,
    verify_plugin_source,
)


class SessionManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def list_sessions(self) -> list[ChatSession]:
        sessions = []
        for path in sorted(self.config.paths.sessions_dir.glob("*.json"), reverse=True):
            try:
                sessions.append(ChatSession.from_file(path))
            except (json.JSONDecodeError, TypeError, OSError):
                continue
        return sessions

    def load(self, session_id: str) -> ChatSession:
        return ChatSession.from_file(self.config.paths.sessions_dir / f"{session_id}.json")

    def save(self, session: ChatSession) -> Path:
        return session.save(self.config.paths.sessions_dir)

    def import_session(self, path: Path) -> ChatSession:
        session = ChatSession.from_file(path)
        session.save(self.config.paths.sessions_dir)
        return session


class PromptManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.path = config.paths.prompts_dir / "prompts.json"
        if not self.path.exists():
            self.save_all([])

    def list(self) -> list[PromptRecord]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [PromptRecord(**item) for item in data]

    def save_all(self, prompts: list[PromptRecord]) -> None:
        self.path.write_text(json.dumps([asdict(p) for p in prompts], indent=2), encoding="utf-8")

    def upsert(self, prompt: PromptRecord) -> None:
        prompts = self.list()
        for idx, existing in enumerate(prompts):
            if existing.id == prompt.id:
                prompt.versions = existing.versions + [{"at": existing.updated_at, "content": existing.content}]
                prompt.updated_at = now_iso()
                prompts[idx] = prompt
                self.save_all(prompts)
                return
        prompts.append(prompt)
        self.save_all(prompts)

    def delete(self, prompt_id: str) -> None:
        self.save_all([p for p in self.list() if p.id != prompt_id])

    def import_file(self, path: Path, category: str = "Imported") -> PromptRecord:
        prompt = PromptRecord(title=path.stem, content=path.read_text(encoding="utf-8"), category=category)
        self.upsert(prompt)
        return prompt

    def export(self, path: Path) -> None:
        shutil.copyfile(self.path, path)


class AgentManager:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.path = config.paths.agents_dir / "agents.json"
        if not self.path.exists():
            self.save_all([])

    def list(self) -> list[AgentProfile]:
        return [AgentProfile(**item) for item in json.loads(self.path.read_text(encoding="utf-8"))]

    def save_all(self, agents: list[AgentProfile]) -> None:
        self.path.write_text(json.dumps([asdict(a) for a in agents], indent=2), encoding="utf-8")

    def upsert(self, agent: AgentProfile) -> None:
        agents = self.list()
        for idx, existing in enumerate(agents):
            if existing.id == agent.id:
                agents[idx] = agent
                self.save_all(agents)
                return
        agents.append(agent)
        self.save_all(agents)

    def get(self, agent_id: str) -> AgentProfile | None:
        return next((a for a in self.list() if a.id == agent_id), None)


class SkillManager:
    """Stores skills as <skills_dir>/<id>/SKILL.md with a small frontmatter header."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.root = config.paths.skills_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, skill_id: str) -> Path:
        return self.root / skill_id / "SKILL.md"

    @staticmethod
    def _serialize(skill: SkillRecord) -> str:
        header = [
            "---",
            f"name: {skill.name}",
            f"description: {skill.description}",
            f"version: {skill.version}",
            f"tags: {','.join(skill.tags)}",
            "---",
            "",
            skill.instructions,
            "",
        ]
        return "\n".join(header)

    @staticmethod
    def _parse(text: str, skill_id: str) -> SkillRecord:
        lines = text.splitlines()
        name = skill_id
        description = ""
        version = "1.0.0"
        tags: list[str] = []
        body_start = 0
        if lines and lines[0].strip() == "---":
            for idx, line in enumerate(lines[1:], start=1):
                if line.strip() == "---":
                    body_start = idx + 1
                    break
                if ":" in line:
                    key, _, value = line.partition(":")
                    key = key.strip().lower()
                    value = value.strip()
                    if key == "name":
                        name = value or name
                    elif key == "description":
                        description = value
                    elif key == "version":
                        version = value or version
                    elif key == "tags":
                        tags = [t.strip() for t in value.split(",") if t.strip()]
        instructions = "\n".join(lines[body_start:]).strip()
        return SkillRecord(
            name=name,
            instructions=instructions,
            description=description,
            version=version,
            tags=tags,
            id=skill_id,
        )

    def list(self) -> list[SkillRecord]:
        skills = []
        for path in sorted(self.root.glob("*/SKILL.md")):
            try:
                skills.append(self._parse(path.read_text(encoding="utf-8"), path.parent.name))
            except OSError:
                continue
        return skills

    def get(self, skill_id: str) -> SkillRecord | None:
        path = self._path(skill_id)
        if not path.exists():
            return None
        return self._parse(path.read_text(encoding="utf-8"), skill_id)

    def upsert(self, skill: SkillRecord) -> None:
        path = self._path(skill.id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self._serialize(skill), encoding="utf-8")

    def delete(self, skill_id: str) -> None:
        path = self._path(skill_id)
        if path.exists():
            path.unlink()
            try:
                path.parent.rmdir()
            except OSError:
                pass

    def import_file(self, path: Path) -> SkillRecord:
        skill = self._parse(path.read_text(encoding="utf-8"), path.stem)
        self.upsert(skill)
        return skill

    def export(self, skill: SkillRecord, path: Path) -> None:
        path.write_text(self._serialize(skill), encoding="utf-8")


def apply_skill_to_session(session: ChatSession, skill: SkillRecord) -> None:
    """Apply a skill's instructions as the chat session's system prompt."""
    session.system_prompt = skill.instructions
    system_message = next((m for m in session.messages if m.role == "system"), None)
    if system_message is not None:
        system_message.content = skill.instructions
    else:
        session.messages.insert(0, ChatMessage("system", skill.instructions))


def apply_agent_to_session(session: ChatSession, agent: AgentProfile, prompts: list[PromptRecord]) -> None:
    """Apply an agent profile to a chat session: model, system prompt, and reasoning options."""
    session.agent_id = agent.id
    if agent.model:
        session.model = agent.model
    prompt = next((p for p in prompts if p.id == agent.system_prompt_id), None)
    if prompt is not None:
        session.system_prompt = prompt.content
        system_message = next((m for m in session.messages if m.role == "system"), None)
        if system_message is not None:
            system_message.content = prompt.content
        else:
            session.messages.insert(0, ChatMessage("system", prompt.content))
    if agent.reasoning_mode == "thinking":
        session.parameters = {**session.parameters, "think": True}


class PluginAPI(Protocol):
    manifest: dict[str, Any]

    def activate(self, context: PluginContext) -> None: ...

    def deactivate(self) -> None: ...


class PluginContext:
    def __init__(self, main_window: Any, config: AppConfig) -> None:
        self.main_window = main_window
        self.config = config
        self.tools: dict[str, Any] = {}
        self.commands: dict[str, Any] = {}
        self.chat_interceptors: list[Any] = []
        self.memory_providers: dict[str, Any] = {}
        self.panels: list[Any] = []
        self.active_plugin_id: str = ""
        self._registrations: dict[str, list[tuple[str, Any]]] = {}

    def _track(self, kind: str, key: Any) -> None:
        if self.active_plugin_id:
            self._registrations.setdefault(self.active_plugin_id, []).append((kind, key))

    def register_tool(self, name: str, callable_: Any) -> None:
        self.tools[name] = callable_
        self._track("tool", name)

    def register_command(self, name: str, callable_: Any) -> None:
        self.commands[name] = callable_
        self._track("command", name)

    def register_chat_interceptor(self, callable_: Any) -> None:
        self.chat_interceptors.append(callable_)
        self._track("chat_interceptor", callable_)

    def register_memory_provider(self, name: str, provider: Any) -> None:
        self.memory_providers[name] = provider
        self._track("memory_provider", name)

    def add_panel(self, title: str, widget: Any, area: Any = None) -> Any:
        dock = self.main_window.add_plugin_panel(title, widget, area)
        self.panels.append(dock)
        self._track("panel", dock)
        return dock

    def unregister_plugin(self, plugin_id: str) -> None:
        for kind, key in self._registrations.pop(plugin_id, []):
            if kind == "tool":
                self.tools.pop(key, None)
            elif kind == "command":
                self.commands.pop(key, None)
            elif kind == "chat_interceptor":
                if key in self.chat_interceptors:
                    self.chat_interceptors.remove(key)
            elif kind == "memory_provider":
                self.memory_providers.pop(key, None)
            elif kind == "panel":
                if key in self.panels:
                    self.panels.remove(key)
                try:
                    key.setVisible(False)
                    key.deleteLater()
                except RuntimeError:
                    pass


class LoadedPlugin:
    def __init__(self, path: Path, module: ModuleType, instance: Any) -> None:
        self.path = path
        self.module = module
        self.instance = instance
        self.manifest = getattr(instance, "manifest", {"id": path.stem, "name": path.stem})


class PluginManager:
    def __init__(self, config: AppConfig, context: PluginContext) -> None:
        self.config = config
        self.context = context
        self.loaded: dict[str, LoadedPlugin] = {}
        self._trusted_keys: list | None = None

    def trusted_keys(self) -> list:
        """Trusted PGP public keys: user-imported keys plus the bundled vendor keyring."""
        if self._trusted_keys is None:
            self._trusted_keys = load_trusted_keys(
                [getattr(self.config.paths, "keys_dir", None), bundled_keys_dir()]
            )
        return self._trusted_keys

    def check_signature(self, path: Path, manifest: dict[str, Any]) -> None:
        """Enforce the embedded-signature trust layer before a plugin may be installed or enabled.

        Plugins whose manifest sets ``requires_signature`` must carry a valid embedded PGP
        signature from a trusted key. Any plugin that carries a signature must verify.
        Unsigned plugins without ``requires_signature`` keep working under ID-based trust.
        """
        result = verify_plugin_source(path.read_text(encoding="utf-8"), self.trusted_keys())
        plugin_id = manifest.get("id", path.stem)
        if manifest.get("requires_signature") and result.status != SIGNATURE_STATUS_VALID:
            raise PermissionError(
                f"Plugin '{plugin_id}' requires a valid embedded PGP signature from a trusted key "
                f"(signature status: {result.status}; {result.detail})."
            )
        if result.status == "invalid":
            raise ValueError(
                f"Plugin '{plugin_id}' has an embedded PGP signature that failed verification: {result.detail}"
            )

    def _validate_manifest(self, manifest: dict[str, Any], path: Path) -> dict[str, Any]:
        required = ("id", "name", "version")
        missing = [key for key in required if not manifest.get(key)]
        if missing:
            raise ValueError(f"Plugin {path.name} manifest missing required keys: {', '.join(missing)}")
        return manifest

    def _read_static_manifest(self, path: Path) -> dict[str, Any]:
        """Read a Plugin.manifest literal without importing or executing plugin code."""
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or node.name != "Plugin":
                continue
            for statement in node.body:
                value_node: ast.expr | None = None
                if isinstance(statement, ast.Assign):
                    if any(isinstance(target, ast.Name) and target.id == "manifest" for target in statement.targets):
                        value_node = statement.value
                elif (
                    isinstance(statement, ast.AnnAssign)
                    and isinstance(statement.target, ast.Name)
                    and statement.target.id == "manifest"
                ):
                    value_node = statement.value
                if value_node is not None:
                    try:
                        manifest = ast.literal_eval(value_node)
                    except (ValueError, SyntaxError) as exc:
                        raise ValueError(
                            f"Plugin {path.name} manifest must be a static literal dictionary"
                        ) from exc
                    if not isinstance(manifest, dict):
                        raise ValueError(f"Plugin {path.name} manifest must be a dictionary")
                    return self._validate_manifest(manifest, path)
        raise ValueError(f"Plugin {path.name} must define a static Plugin.manifest dictionary")

    def plugin_paths(self) -> list[Path]:
        paths = list(self.config.paths.plugins_dir.glob("*.py"))
        if self.config.developer_mode:
            repo_plugins = Path.cwd() / "plugins"
            if repo_plugins.exists():
                paths.extend(repo_plugins.glob("*.py"))
        return sorted(set(paths))

    def discover(self) -> list[dict[str, Any]]:
        discovered = []
        for path in self.plugin_paths():
            manifest = {"id": path.stem, "name": path.stem, "path": str(path)}
            try:
                manifest.update(self._read_static_manifest(path))
            except Exception as exc:  # noqa: BLE001 - discovery must isolate invalid plugins
                manifest["error"] = str(exc)
            if "error" not in manifest:
                try:
                    result = verify_plugin_source(
                        path.read_text(encoding="utf-8"), self.trusted_keys()
                    )
                    manifest["signature"] = result.status
                    if result.fingerprint:
                        manifest["signer"] = result.fingerprint
                except Exception as exc:  # noqa: BLE001 - signature inspection must not break discovery
                    manifest["signature"] = "invalid"
                    manifest["signature_error"] = str(exc)
                manifest["requires_signature"] = bool(manifest.get("requires_signature", False))
            discovered.append(manifest)
        return discovered

    def load_enabled(self) -> None:
        for path in self.plugin_paths():
            try:
                manifest = self._read_static_manifest(path)
            except Exception:  # noqa: BLE001, S112 - one invalid plugin must not block startup
                continue
            if self.config.enabled_plugins.get(manifest["id"], False):
                try:
                    self.enable(path)
                except (PermissionError, ImportError, RuntimeError, ValueError):
                    continue

    def trust(self, plugin_id: str) -> None:
        if not any(p.get("id") == plugin_id and not p.get("error") for p in self.discover()):
            raise ValueError(f"Plugin '{plugin_id}' is not a valid discovered plugin")
        if plugin_id not in self.config.trusted_plugins:
            self.config.trusted_plugins.append(plugin_id)
            self.config.save()

    def untrust(self, plugin_id: str) -> None:
        self.disable(plugin_id)
        if plugin_id in self.config.trusted_plugins:
            self.config.trusted_plugins.remove(plugin_id)
        self.config.save()

    def install(self, source: Path) -> Path:
        """Copy a plugin file into the user plugin directory after manifest and signature checks."""
        manifest = self._read_static_manifest(source)
        self.check_signature(source, manifest)
        dest = self.config.paths.plugins_dir / source.name
        self.config.paths.plugins_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        return dest

    def enable(self, path: Path) -> None:
        manifest = self._read_static_manifest(path)
        plugin_id = manifest["id"]
        if plugin_id not in self.config.trusted_plugins:
            raise PermissionError(
                f"Plugin '{plugin_id}' is not trusted. Add it to trusted_plugins before enabling."
            )
        self.check_signature(path, manifest)

        module = self._load_module(path)
        cls = getattr(module, "Plugin", None)
        if cls is None:
            raise ValueError(f"Plugin {path.name} does not define a Plugin class")
        instance = cls()
        runtime_manifest = self._validate_manifest(getattr(instance, "manifest", {}), path)
        if runtime_manifest.get("id") != plugin_id:
            raise ValueError(f"Plugin {path.name} manifest ID changed between discovery and load")
        self.context.active_plugin_id = plugin_id
        try:
            instance.activate(self.context)
        except Exception:
            self.context.unregister_plugin(plugin_id)
            self.context.active_plugin_id = ""
            raise
        self.context.active_plugin_id = ""
        self.loaded[plugin_id] = LoadedPlugin(path, module, instance)
        self.config.enabled_plugins[plugin_id] = True
        self.config.save()

    def disable(self, plugin_id: str) -> None:
        loaded = self.loaded.pop(plugin_id, None)
        if loaded:
            loaded.instance.deactivate()
        self.context.unregister_plugin(plugin_id)
        self.config.enabled_plugins[plugin_id] = False
        self.config.save()

    def reload(self) -> None:
        enabled_plugin_ids = [
            plugin_id
            for plugin_id in self.loaded
            if self.config.enabled_plugins.get(plugin_id, False)
        ]
        for plugin_id in list(self.loaded):
            self.disable(plugin_id)
        for plugin_id in enabled_plugin_ids:
            self.config.enabled_plugins[plugin_id] = True
        self.config.save()
        self.load_enabled()

    def remove(self, plugin_id: str) -> None:
        loaded = self.loaded.get(plugin_id)
        path = loaded.path if loaded else None
        if path is None:
            for item in self.discover():
                if item.get("id") == plugin_id:
                    path = Path(item["path"])
                    break
        self.untrust(plugin_id)
        self.config.enabled_plugins.pop(plugin_id, None)
        self.config.save()
        if path is not None and path.exists():
            path.unlink()

    def _load_module(self, path: Path) -> ModuleType:
        spec = importlib.util.spec_from_file_location(f"myloai_user_plugin_{path.stem}", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load plugin at {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
