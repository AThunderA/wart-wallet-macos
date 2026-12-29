# WART Wallet for macOS · Beta 5.1.1

[Download ZIP](https://github.com/AThunderA/wart-wallet-macos/releases/download/v5.1.1-beta/Wart-Beta5.1.1-arm64.zip) · [SHA-256](SHA256SUMS.txt) · [Installation](INSTALL.md) · [Release notes](https://github.com/AThunderA/wart-wallet-macos/releases/tag/v5.1.1-beta) · [Security](SECURITY.md)

## macOS Beta 5.1.1 · Apple Silicon

Use the ZIP to replace the 5.1 DMG installation if startup reports “Integrity check failed”. Quit Wart and back up each account before replacing only Wart.app. Keep your wallet data.

Recover interrupted password changes on startup and preserve transfer rules. Correct pending transfers and new account balances. This cannot repair accounts already split by an older version. Apple Silicon only. Ad hoc signed, not notarized. Offline tests passed. Native UI and Touch ID remain unverified.

- Review the amount, network fee and total. If the automatic fee changes, review the updated total again before signing.
- See a receipt with a copyable transaction ID. While unlocked, the wallet checks pending transfers across two nodes and shows progress up to 2/2. If the result is unknown, check the transaction before retrying. Do not resend.
- Auto-lock measures inactivity. Choose 2, 5 or 15 minutes under **Security → Security settings**. The default is 15 minutes.
- For Touch ID approval, enable both Touch ID and **Verify each transfer**. Dual verification still requires system authentication and the wallet password.
- **Quick send remains enabled by default.** Anyone who can access an unlocked session can confirm a payment. Automatic fees above 0.3 WART pause sending.

Back up each account before updating. Use a disposable test account. This unofficial wallet sends real WART on Legacy mainnet. It is ad hoc signed, unaudited and not Apple-notarized. Gatekeeper may block it. Offline tests and strict signature checks passed. End-to-end GUI, Touch ID and mainnet transfers remain unverified.

## What to review

- Local wallet encryption, backup verification and password rotation in `wallet.py` and `verify_backup.py`
- macOS authentication in `Verify.swift` and recoverable signatures in `sign.c`
- Fee selection, transaction serialization, dual-node confirmation and handling of interrupted broadcasts
- Per-account recipient lists, transfer limits and switching between accounts

The app uses two public RPC endpoints by default. These services can see your IP and queried addresses. Matching replies do not prove chain validity. Custom endpoints support read-only queries. Private keys enter process memory during use. They are not stored in Secure Enclave. A password change does not revoke old backups. Local transfer rules and pending holds are not portable with a backup.

## Build from a fresh checkout

Use Apple Silicon macOS, Xcode Command Line Tools, Git and Python 3.14 with Tk. Inspect the scripts first. The native build fetches Bitcoin Core's libsecp256k1 and checks out the commit pinned in build-native.sh.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash build-native.sh
```

The output is `dist/Wart.app`. It is signed ad hoc, without Apple Developer ID or notarization. Local builds are not independently verified releases.

## Offline checks

Run in a macOS desktop session with device authentication available. Tests create temporary accounts. The payment tests use simulated RPC responses. Do not run Python with optimization enabled because the tests use assertions.

```sh
python accounts_test.py
python payments_test.py
python qa48.py
python check49.py
python flow_test.py
dist/Wart.app/Contents/MacOS/Wart --test
```

Launching without `--test` uses the real local wallet directory under `~/Library/Application Support/WartLocal/`. Mainnet transfer and cross-wallet recovery have not been independently verified.

## Feedback

For ordinary bugs include your macOS version, steps and expected behavior. Never post passwords, private keys, wallet files, backups or identifying transaction records. Please report sensitive findings privately to the repository owner.

## Credits

[Warthog Core](https://github.com/warthog-network/core) · [Brand assets](https://github.com/warthog-network/brand-kit) · [libsecp256k1](https://github.com/bitcoin-core/secp256k1). Montserrat is included under the license in brand/OFL.txt. This project is independent of Warthog Network. No license for the original application code has been selected.
