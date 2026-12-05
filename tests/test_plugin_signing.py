import warnings
from pathlib import Path
from types import SimpleNamespace

import pytest

from myloai.core.managers import PluginContext, PluginManager
from myloai.core.plugin_signing import (
    SIGNATURE_STATUS_INVALID,
    SIGNATURE_STATUS_NONE,
    SIGNATURE_STATUS_VALID,
    bundled_keys_dir,
    canonical_payload,
    extract_signature,
    generate_signing_keypair,
    load_trusted_keys,
    sign_source,
    verify_plugin_source,
)

warnings.filterwarnings("ignore")

PLUGIN_TEMPLATE = """class Plugin:
    manifest = {manifest}

    def activate(self, context):
        pass

    def deactivate(self):
        pass
"""


@pytest.fixture(scope="module")
def signing_key():
    return generate_signing_keypair("MyLoAI Test Signer <test@example.com>", key_size=2048)


@pytest.fixture()
def public_key_blob(signing_key):
    return str(signing_key.pubkey)


class FakeConfig:
    def __init__(self, plugins_dir: Path) -> None:
        self.paths = SimpleNamespace(plugins_dir=plugins_dir, keys_dir=plugins_dir / "keys")
        self.developer_mode = False
        self.enabled_plugins = {}
        self.trusted_plugins = []

    def save(self) -> None:
        pass


def make_manager(tmp_path: Path) -> PluginManager:
    plugins_dir = tmp_path / "plugins"
    plugins_dir.mkdir(exist_ok=True)
    config = FakeConfig(plugins_dir)
    return PluginManager(config, PluginContext(SimpleNamespace(), config))


def write_plugin(tmp_path: Path, plugin_id: str, requires_signature: bool = False) -> Path:
    manifest = f"{{'id': '{plugin_id}', 'name': '{plugin_id}', 'version': '1.0.0'"
    if requires_signature:
        manifest += ", 'requires_signature': True"
    manifest += "}"
    path = tmp_path / "plugins" / f"{plugin_id}.py"
    path.write_text(PLUGIN_TEMPLATE.format(manifest=manifest), encoding="utf-8")
    return path


def trust_and_enable(manager: PluginManager, path: Path, plugin_id: str) -> None:
    manager.trust(plugin_id)
    manager.enable(path)


def test_sign_and_verify_roundtrip(signing_key):
    from pgpy import PGPKey

    source = PLUGIN_TEMPLATE.format(manifest="{'id': 'demo', 'name': 'Demo', 'version': '1.0.0'}")
    signed = sign_source(source, signing_key)
    assert extract_signature(signed) is not None
    keys = [PGPKey.from_blob(str(signing_key.pubkey))[0]]
    result = verify_plugin_source(signed, keys)
    assert result.status == SIGNATURE_STATUS_VALID
    assert result.fingerprint == str(signing_key.fingerprint)
    assert canonical_payload(signed) == canonical_payload(source)


def test_tampered_source_fails_verification(signing_key):
    from pgpy import PGPKey

    signed = sign_source(PLUGIN_TEMPLATE.format(manifest="{'id': 'demo'}"), signing_key)
    tampered = signed.replace("pass", "raise RuntimeError('tampered')", 1)
    keys = [PGPKey.from_blob(str(signing_key.pubkey))[0]]
    assert verify_plugin_source(tampered, keys).status == SIGNATURE_STATUS_INVALID


def test_unsigned_source_reports_none():
    result = verify_plugin_source(PLUGIN_TEMPLATE.format(manifest="{'id': 'demo'}"), [])
    assert result.status == SIGNATURE_STATUS_NONE


def test_plugin_signing_works_without_stdlib_imghdr():
    """Python 3.13 removed imghdr (PEP 594); pgpy must still import and verify."""
    import subprocess
    import sys

    code = (
        "import importlib.abc, sys\n"
        "class Blocker(importlib.abc.MetaPathFinder):\n"
        "    def find_spec(self, name, path=None, target=None):\n"
        "        if name == 'imghdr':\n"
        "            raise ModuleNotFoundError(\"No module named 'imghdr'\")\n"
        "sys.meta_path.insert(0, Blocker())\n"
        "sys.modules.pop('imghdr', None)\n"
        "from myloai.core.plugin_signing import generate_signing_keypair, sign_source, verify_plugin_source\n"
        "from pgpy import PGPKey\n"
        "key = generate_signing_keypair('T <t@e.com>', key_size=2048)\n"
        "signed = sign_source(\"class Plugin:\\n    manifest = {'id': 'x'}\\n\", key)\n"
        "r = verify_plugin_source(signed, [PGPKey.from_blob(str(key.pubkey))[0]])\n"
        "assert r.status == 'valid', r\n"
        "print('OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code], check=False, capture_output=True, text=True, timeout=120
    )
    assert proc.returncode == 0, proc.stderr
    assert "OK" in proc.stdout


def test_bundled_keys_dir_resolves_in_source_checkout():
    keys_dir = bundled_keys_dir()
    assert keys_dir.is_dir()
    assert (keys_dir / "README.md").exists()


def test_load_trusted_keys_skips_unreadable_files(tmp_path, public_key_blob):
    keys_dir = tmp_path / "keys"
    keys_dir.mkdir()
    (keys_dir / "signer.asc").write_text(public_key_blob, encoding="utf-8")
    (keys_dir / "broken.asc").write_text("not a key", encoding="utf-8")
    keys = load_trusted_keys([keys_dir, None, tmp_path / "missing"])
    assert len(keys) == 1


def test_discover_reports_signature_status(tmp_path, signing_key, public_key_blob):
    manager = make_manager(tmp_path)
    keys_dir = tmp_path / "plugins" / "keys"
    keys_dir.mkdir()
    (keys_dir / "signer.asc").write_text(public_key_blob, encoding="utf-8")
    path = write_plugin(tmp_path, "signed_demo", requires_signature=True)
    path.write_text(sign_source(path.read_text(encoding="utf-8"), signing_key), encoding="utf-8")

    unsigned = write_plugin(tmp_path, "plain_demo")
    discovered = {p["id"]: p for p in manager.discover()}
    assert discovered["signed_demo"]["signature"] == SIGNATURE_STATUS_VALID
    assert discovered["signed_demo"]["signer"] == str(signing_key.fingerprint)
    assert discovered["signed_demo"]["requires_signature"] is True
    assert discovered["plain_demo"]["signature"] == SIGNATURE_STATUS_NONE
    assert unsigned.exists()


def test_requires_signature_without_signature_is_blocked(tmp_path):
    manager = make_manager(tmp_path)
    path = write_plugin(tmp_path, "required_unsigned", requires_signature=True)
    manager.trust("required_unsigned")
    with pytest.raises(PermissionError):
        manager.enable(path)
    assert "required_unsigned" not in manager.loaded


def test_signed_plugin_with_trusted_key_enables(tmp_path, signing_key, public_key_blob):
    manager = make_manager(tmp_path)
    keys_dir = tmp_path / "plugins" / "keys"
    keys_dir.mkdir()
    (keys_dir / "signer.asc").write_text(public_key_blob, encoding="utf-8")
    path = write_plugin(tmp_path, "signed_ok", requires_signature=True)
    path.write_text(sign_source(path.read_text(encoding="utf-8"), signing_key), encoding="utf-8")
    trust_and_enable(manager, path, "signed_ok")
    assert "signed_ok" in manager.loaded


def test_signed_plugin_with_untrusted_key_is_blocked(tmp_path, signing_key):
    manager = make_manager(tmp_path)
    path = write_plugin(tmp_path, "signed_untrusted", requires_signature=True)
    path.write_text(sign_source(path.read_text(encoding="utf-8"), signing_key), encoding="utf-8")
    manager.trust("signed_untrusted")
    with pytest.raises(PermissionError):
        manager.enable(path)
    assert "signed_untrusted" not in manager.loaded


def test_invalid_signature_is_blocked_even_without_requirement(tmp_path, signing_key):
    manager = make_manager(tmp_path)
    keys_dir = tmp_path / "plugins" / "keys"
    keys_dir.mkdir()
    (keys_dir / "signer.asc").write_text(str(signing_key.pubkey), encoding="utf-8")
    path = write_plugin(tmp_path, "tampered")
    signed = sign_source(path.read_text(encoding="utf-8"), signing_key)
    path.write_text(signed.replace("pass", "evil()", 1), encoding="utf-8")
    manager.trust("tampered")
    with pytest.raises(ValueError):
        manager.enable(path)
    assert "tampered" not in manager.loaded


def test_unsigned_plugin_without_requirement_still_enables(tmp_path):
    manager = make_manager(tmp_path)
    path = write_plugin(tmp_path, "plain_ok")
    trust_and_enable(manager, path, "plain_ok")
    assert "plain_ok" in manager.loaded


def test_install_enforces_signature(tmp_path, signing_key, public_key_blob):
    manager = make_manager(tmp_path)
    keys_dir = tmp_path / "plugins" / "keys"
    keys_dir.mkdir()
    (keys_dir / "signer.asc").write_text(public_key_blob, encoding="utf-8")
    source_dir = tmp_path / "source"
    source_dir.mkdir()

    unsigned_required = source_dir / "req.py"
    unsigned_required.write_text(
        PLUGIN_TEMPLATE.format(
            manifest="{'id': 'req', 'name': 'Req', 'version': '1.0.0', 'requires_signature': True}"
        ),
        encoding="utf-8",
    )
    with pytest.raises(PermissionError):
        manager.install(unsigned_required)
    assert not (tmp_path / "plugins" / "req.py").exists()

    signed = source_dir / "ok.py"
    body = PLUGIN_TEMPLATE.format(
        manifest="{'id': 'ok', 'name': 'Ok', 'version': '1.0.0', 'requires_signature': True}"
    )
    signed.write_text(sign_source(body, signing_key), encoding="utf-8")
    dest = manager.install(signed)
    assert dest.exists()
    assert dest == tmp_path / "plugins" / "ok.py"
