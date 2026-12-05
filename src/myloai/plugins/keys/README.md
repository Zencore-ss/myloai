# Bundled plugin signing keys

Drop vendor (first-party) PGP **public** keys here as `*.asc` files. MyLoAI loads every
key in this directory, plus every key in the user keys directory (`<data dir>/keys/*.asc`),
into the trusted keyring used to verify embedded plugin signatures.

Only public keys belong here. Never commit private keys. Use `scripts/sign_plugin.py` to
sign first-party plugins and to generate keypairs.
