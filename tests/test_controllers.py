from types import SimpleNamespace

from myloai.core.domain import ChatMessage, ChatSession
from myloai.ui.controllers.chat_controller import ChatController


class FakeWindow:
    def __init__(self, session):
        self.tab = SimpleNamespace(session=session, input=SimpleNamespace(_text="", toPlainText=lambda: self.tab.input._text, clear=lambda: setattr(self.tab.input, "_text", "")))
        self.title = ""
        self.generated = False
        self.saved = False
        self.logs = []
        self.ask_int_result = (0, False)
        self.ask_multiline_text_result = ("", False)

    def current_tab(self):
        return self.tab

    def ask_int(self, *_args, **_kwargs):
        return self.ask_int_result

    def ask_multiline_text(self, *_args, **_kwargs):
        return self.ask_multiline_text_result

    def set_tab_title(self, title):
        self.title = title

    def render_tab(self, tab):
        pass

    def generate_for_tab(self, tab):
        self.generated = True

    def refresh_sessions(self):
        self.saved = True

    def log(self, text):
        self.logs.append(text)

    def open_session(self, session_id):
        self.opened = session_id


class FakeSessions:
    def save(self, session):
        self.last = session


def test_send_and_regenerate_regression():
    session = ChatSession(provider="p", model="m")
    window = FakeWindow(session)
    sessions = FakeSessions()
    controller = ChatController(sessions, SimpleNamespace(paths=SimpleNamespace(sessions_dir=None)), window)

    window.tab.input._text = "hello"
    controller.send_message()
    assert session.messages[-1].role == "user"
    assert window.generated is True

    session.messages.append(ChatMessage("assistant", "answer"))
    window.generated = False
    controller.regenerate()
    assert session.messages[-1].role == "user"
    assert window.generated is True


def test_save_current_regression():
    session = ChatSession(provider="p", model="m")
    window = FakeWindow(session)
    sessions = FakeSessions()
    controller = ChatController(sessions, SimpleNamespace(paths=SimpleNamespace(sessions_dir=None)), window)

    controller.save_current()
    assert sessions.last is session
    assert window.saved is True
    assert "Saved chat session" in window.logs

from myloai.ui.controllers.model_controller import ModelController
from myloai.ui.controllers.plugin_controller import PluginController


def test_edit_message_uses_visible_index_and_skips_internal_system():
    session = ChatSession(provider="p", model="m")
    hidden = ChatMessage("system", "internal", metadata={"internal": True, "source": "app"})
    user = ChatMessage("user", "hello")
    assistant = ChatMessage("assistant", "answer")
    session.messages = [hidden, user, assistant]
    window = FakeWindow(session)
    window.ask_int_result = (1, True)
    window.ask_multiline_text_result = ("edited", True)
    sessions = FakeSessions()
    controller = ChatController(sessions, SimpleNamespace(paths=SimpleNamespace(sessions_dir=None)), window)

    controller.edit_message(None)

    assert hidden.content == "internal"
    assert user.content == "edited"


def test_delete_message_uses_visible_index_and_skips_internal_system():
    session = ChatSession(provider="p", model="m")
    hidden = ChatMessage("system", "internal", metadata={"internal": True, "source": "app"})
    user = ChatMessage("user", "hello")
    assistant = ChatMessage("assistant", "answer")
    session.messages = [hidden, user, assistant]
    window = FakeWindow(session)
    window.ask_int_result = (1, True)
    sessions = FakeSessions()
    controller = ChatController(sessions, SimpleNamespace(paths=SimpleNamespace(sessions_dir=None)), window)

    controller.delete_message(None)

    assert hidden in session.messages
    assert user not in session.messages
    assert assistant in session.messages


def test_model_create_delegates_to_editor():
    called = {"open": False}

    class ModelWindow:
        def open_modelfile_editor(self):
            called["open"] = True

    ctrl = ModelController(SimpleNamespace(active_profile=lambda: None), ModelWindow())
    ctrl.create_model()
    assert called["open"] is True


def test_plugin_reload_regression():
    called = {"reload": False}

    class Plugins:
        def reload(self):
            called["reload"] = True

    class PWindow:
        def __init__(self):
            self.logs = []

        def log(self, text):
            self.logs.append(text)

    win = PWindow()
    ctrl = PluginController(Plugins(), SimpleNamespace(paths=SimpleNamespace(plugins_dir=None)), win)
    ctrl.reload_plugins()
    assert called["reload"] is True
    assert "Plugins reloaded" in win.logs
