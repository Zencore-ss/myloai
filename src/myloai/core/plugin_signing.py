"""Embedded PGP signature support for MyLoAI plugins.

PGPy 0.6.0 imports the stdlib ``imghdr`` module, which was removed in Python 3.13
(PEP 594). PGPy only calls ``imghdr.what`` when detecting user-id photo types, which
MyLoAI never uses, so a minimal stand-in module is registered below when the real one
is unavailable. Without it, ``import pgpy`` fails on Python 3.13+ and takes the whole
application down at import time.
"""

from __future__ import annotations

import ast
import importlib.util
import logging
import sys
import types
import warnings
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

try:
    _has_imghdr = importlib.util.find_spec("imghdr") is not None
except ModuleNotFoundError:
    _has_imghdr = False
if not _has_imghdr:
    _imghdr_shim = types.ModuleType("imghdr")
    _imghdr_shim.what = lambda file, h=None: None
    sys.modules["imghdr"] = _imghdr_shim

from pgpy import PGPKey, PGPSignature
from pgpy.constants import HashAlgorithm

LOG = logging.getLogger(__name__)

SIGNATURE_VARIABLE = "_PGP_SIGNATURE"
SIGNATURE_STATUS_NONE = "none"
SIGNATURE_STATUS_VALID = "valid"
SIGNATURE_STATUS_INVALID = "invalid"


@dataclass(slots=True)
class SignatureResult:
    status: str
    fingerprint: str = ""
    detail: str = ""


def _signature_statement_span(source: str) -> tuple[int, int] | None:
    """Return the 1-based inclusive line span of the module-level _PGP_SIGNATURE assignment."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        target = None
        if isinstance(node, ast.Assign):
            target = node.targets
        elif isinstance(node, ast.AnnAssign):
            target = [node.target]
        if target and any(isinstance(t, ast.Name) and t.id == SIGNATURE_VARIABLE for t in target):
            return node.lineno, node.end_lineno or node.lineno
    return None


def canonical_payload(source: str) -> bytes:
    """The bytes that are signed: the plugin source without the signature statement.

    Trailing newlines are normalized so embedding or removing the signature block
    does not change the signed bytes.
    """
    span = _signature_statement_span(source)
    if span is None:
        text = source
    else:
        lines = source.splitlines(keepends=True)
        text = "".join(lines[: span[0] - 1] + lines[span[1] :])
    return (text.rstrip("\n") + "\n").encode("utf-8")


def extract_signature(source: str) -> str | None:
    """Return the embedded ASCII-armored signature, or None when the plugin is unsigned."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        value = None
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == SIGNATURE_VARIABLE for t in node.targets)
            or (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id == SIGNATURE_VARIABLE
            )
        ):
            value = node.value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return value.value
    return None


def bundled_keys_dir() -> Path:
    """Directory of vendor-bundled trusted public keys (frozen builds and source checkouts)."""
    frozen_root = getattr(sys, "_MEIPASS", "")
    if frozen_root:
        candidate = Path(frozen_root) / "myloai" / "plugins" / "keys"
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parents[1] / "plugins" / "keys"


def load_trusted_keys(directories: Iterable[Path | None]) -> list[PGPKey]:
    """Load every readable public key (*.asc / *.gpg) from the given directories."""
    keys: list[PGPKey] = []
    for directory in directories:
        if directory is None or not Path(directory).is_dir():
            continue
        for file in sorted(Path(directory).glob("*.asc")) + sorted(Path(directory).glob("*.gpg")):
            try:
                key, _ = PGPKey.from_blob(file.read_text(encoding="utf-8"))
                keys.append(key)
            except Exception as exc:  # noqa: BLE001 - one bad key file must not break the keyring
                LOG.warning("Skipping unreadable signing key %s: %s", file, exc)
    return keys


def verify_plugin_source(source: str, keys: list[PGPKey]) -> SignatureResult:
    """Verify the embedded detached signature of a plugin against trusted keys."""
    armored = extract_signature(source)
    if armored is None:
        return SignatureResult(SIGNATURE_STATUS_NONE, detail="no embedded signature")
    try:
        signature = PGPSignature.from_blob(armored)
    except Exception as exc:  # noqa: BLE001 - malformed armor is an invalid signature
        return SignatureResult(SIGNATURE_STATUS_INVALID, detail=f"malformed signature: {exc}")
    payload = canonical_payload(source)
    for key in keys:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                result = key.verify(payload, signature)
        except Exception as exc:  # noqa: BLE001 - verification failure means invalid
            LOG.debug("Signature check against key %s failed: %s", key.fingerprint, exc)
            continue
        if result:
            return SignatureResult(SIGNATURE_STATUS_VALID, fingerprint=str(key.fingerprint))
    return SignatureResult(SIGNATURE_STATUS_INVALID, detail="no trusted key verifies the signature")


def embed_signature(source: str, armored_signature: str) -> str:
    """Return plugin source with the embedded _PGP_SIGNATURE block set to the given armor."""
    span = _signature_statement_span(source)
    lines = source.splitlines(keepends=True)
    if span is not None:
        lines = lines[: span[0] - 1] + lines[span[1] :]
    cleaned = "".join(lines).rstrip("\n") + "\n"
    block = f'{SIGNATURE_VARIABLE} = """{armored_signature}"""\n'
    return cleaned + "\n" + block


def sign_source(source: str, private_key: PGPKey) -> str:
    """Sign the canonical payload of plugin source and embed the detached signature."""
    payload = canonical_payload(source)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        signature = private_key.sign(payload, hash_algorithm=HashAlgorithm.SHA256)
    return embed_signature(source, str(signature))


def generate_signing_keypair(userid: str, key_size: int = 4096) -> PGPKey:
    """Generate a new RSA signing keypair (used by scripts/sign_plugin.py and tests)."""
    from pgpy import PGPUID
    from pgpy.constants import KeyFlags, PubKeyAlgorithm

    key = PGPKey.new(PubKeyAlgorithm.RSAEncryptOrSign, key_size)
    key.add_uid(
        PGPUID.new(userid), usage={KeyFlags.Certify, KeyFlags.Sign}, hashes=[HashAlgorithm.SHA256]
    )
    return key


def load_private_key(path: Path, passphrase: str = "") -> PGPKey:
    key, _ = PGPKey.from_blob(path.read_text(encoding="utf-8"))
    if passphrase:
        key.unlock(passphrase)
    return key
