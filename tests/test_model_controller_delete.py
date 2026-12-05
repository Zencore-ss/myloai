from types import SimpleNamespace

from myloai.ui.controllers.model_controller import ModelController


class _Window:
    def __init__(self, model_name="", confirm=True):
        self._model_name = model_name
        self._confirm = confirm
        self.infos = []
        self.async_calls = []

    def model_name(self):
        return self._model_name

    def show_info(self, title, text):
        self.infos.append((title, text))

    def ask_confirm(self, _title, _text):
        if not self._confirm:
            raise AssertionError("ask_confirm should not be called")
        return True

    def refresh_backend(self):
        pass

    def run_async(self, coro_factory, done_msg, **kwargs):
        self.async_calls.append((coro_factory, done_msg, kwargs))

    def open_modelfile_editor(self):
        pass


def test_delete_model_without_selection_shows_info():
    window = _Window(model_name="", confirm=False)
    ctrl = ModelController(SimpleNamespace(active_profile=lambda: None), window)
    ctrl.delete_model(parent=None)

    assert window.infos == [("Delete Model", "Select a model before attempting deletion.")]
    assert window.async_calls == []


def test_delete_model_confirmed_runs_async(monkeypatch):
    window = _Window(model_name="llama3:8b")
    ctrl = ModelController(SimpleNamespace(active_profile=lambda: SimpleNamespace()), window)

    monkeypatch.setattr("myloai.ui.controllers.model_controller.create_backend", lambda _profile: SimpleNamespace(delete_model=lambda _name: None))

    ctrl.delete_model(parent=None)

    assert len(window.async_calls) == 1
    assert window.async_calls[0][1] == "Delete model llama3:8b"
    assert window.async_calls[0][2]["start_msg"] == "Delete model llama3:8b"
    assert window.async_calls[0][2]["error_title"] == "Delete Model"
