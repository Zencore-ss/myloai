#!/usr/bin/env python3
"""Sign a MyLoAI plugin with an embedded PGP signature.

Usage:
    python scripts/sign_plugin.py plugins/my_plugin.py --key /path/to/private-key.asc
    MYLOAI_PLUGIN_KEY_PASSPHRASE=... python scripts/sign_plugin.py plugins/my_plugin.py --key key.asc
    python scripts/sign_plugin.py --generate "MyLoAI Release <release@example.com>"

The private key is read from disk or from the environment and is never written anywhere.
After signing, distribute the public key (--print-public-key) into the bundled keyring
(src/myloai/plugins/keys/) for first-party plugins, or into the user keys directory
(<data dir>/keys/*.asc) for third-party plugins.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from myloai.core.plugin_signing import (
    bundled_keys_dir,
    generate_signing_keypair,
    load_private_key,
    load_trusted_keys,
    sign_source,
    verify_plugin_source,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Embed a PGP signature in a MyLoAI plugin file.")
    parser.add_argument("plugin", type=Path, nargs="?", help="Path to the plugin .py file to sign.")
    parser.add_argument(
        "--key", type=Path, help="Private key file. Defaults to $MYLOAI_PLUGIN_SIGNING_KEY."
    )
    parser.add_argument(
        "--passphrase-env",
        default="MYLOAI_PLUGIN_KEY_PASSPHRASE",
        help="Environment variable holding the private key passphrase (default: MYLOAI_PLUGIN_KEY_PASSPHRASE).",
    )
    parser.add_argument(
        "--generate", metavar="USERID", help="Generate a new signing keypair instead of signing."
    )
    parser.add_argument(
        "--print-public-key", action="store_true", help="Print the public key of --key and exit."
    )
    args = parser.parse_args()

    if args.generate:
        key = generate_signing_keypair(args.generate)
        stem = args.generate.split()[0].lower()
        private_path = Path(f"{stem}-private-key.asc")
        public_path = Path(f"{stem}-public-key.asc")
        private_path.write_text(str(key), encoding="utf-8")
        public_path.write_text(str(key.pubkey), encoding="utf-8")
        print(f"private key: {private_path} (keep secret, never commit)")
        print(f"public key:  {public_path} (fingerprint {key.fingerprint})")
        return 0

    key_path = args.key or Path(os.environ.get("MYLOAI_PLUGIN_SIGNING_KEY", ""))
    if not key_path or not key_path.exists():
        parser.error("a private key is required: pass --key or set MYLOAI_PLUGIN_SIGNING_KEY")
    private_key = load_private_key(key_path, os.environ.get(args.passphrase_env, ""))

    if args.print_public_key:
        print(str(private_key.pubkey))
        return 0

    if args.plugin is None:
        parser.error("a plugin file is required when signing")
    source = args.plugin.read_text(encoding="utf-8")
    signed = sign_source(source, private_key)
    args.plugin.write_text(signed, encoding="utf-8")
    result = verify_plugin_source(signed, load_trusted_keys([bundled_keys_dir()]))
    print(f"signed {args.plugin} (signer fingerprint {private_key.fingerprint})")
    print(f"self-check against bundled keyring: {result.status}")
    if result.status != "valid":
        print(
            "note: add the public key to src/myloai/plugins/keys/ so the app trusts this signature"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
