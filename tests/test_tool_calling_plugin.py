import shutil
from pathlib import Path
from types import SimpleNamespace

from myloai.core.managers import PluginContext, PluginManager

REPO_PLUGIN = Path(__file__).resolve().parents[1] / "plugins" / "tool_calling_plugin.py"
EXPECTED_TOOLS = {"calculator", "text_stats", "current_time", "slugify"}


class FakeConfig:
    def __init__(self, plugins_dir: Path) -> None:
        self.paths = SimpleNamespace(plugins_dir=plugins_dir)
        self.developer_mode = False
        self.enabled_plugins = {}
        self.trusted_plugins = []

    def save(self) -> None:
        pass


def make_main_window():
    dock = SimpleNamespace(setVisible=lambda visible: None, deleteLater=lambda: None)
    return SimpleNamespace(add_plugin_panel=lambda title, widget, area=None: dock)


def load_plugin(tmp_path):
    plugins_dir = tmp_path / "plugins"
    plugins_dir.mkdir()
    shutil.copy(REPO_PLUGIN, plugins_dir / REPO_PLUGIN.name)
    config = FakeConfig(plugins_dir)
    context = PluginContext(make_main_window(), config)
    manager = PluginManager(config, context)
    manager.trust("tool_calling_plugin")
    manager.enable(plugins_dir / REPO_PLUGIN.name)
    return context, manager


def test_tool_calling_plugin_registers_expected_tools(tmp_path):
    context, _ = load_plugin(tmp_path)
    assert EXPECTED_TOOLS.issubset(set(context.tools))
    assert len(context.panels) == 1


def test_tool_calling_plugin_tools_execute(tmp_path):
    context, _ = load_plugin(tmp_path)
    assert context.tools["calculator"](text="12 * (3 + 4)") == "84"
    assert context.tools["calculator"](text="2 ** 10") == "1024"
    assert context.tools["calculator"](text="1 / 0").startswith("error:")
    assert context.tools["calculator"](text="__import__('os')").startswith("error:")
    assert "words: 4" in context.tools["text_stats"](text="one two three four")
    assert context.tools["current_time"](text="").endswith("+00:00")
    assert context.tools["slugify"](text="Hello, MyLoAI World!") == "hello-myloai-world"


def test_tool_calling_plugin_registrations_removed_on_disable(tmp_path):
    context, manager = load_plugin(tmp_path)
    manager.disable("tool_calling_plugin")
    assert not EXPECTED_TOOLS & set(context.tools)
    assert context.panels == []
