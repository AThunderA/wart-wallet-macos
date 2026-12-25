# WART Wallet for macOS · Beta 4.9

An unofficial Apple Silicon desktop wallet for Warthog Legacy mainnet. This source snapshot is for community review. It is unaudited and can broadcast real transactions. Use disposable accounts for testing. Never import a primary key or deposit significant funds.

## macOS Beta 4.9 · Apple Silicon

- Unlock with your wallet password or enable Touch ID on a supported Mac. New and changed passwords require at least 8 characters. Existing passwords still work.
- **Quick send is on by default, including after an upgrade.** Confirm the recipient and total to send. Anyone with access to the unlocked wallet can send during the session. The signing key stays in memory for quick sends.
- The default lock timer is now 15 minutes from unlock, up from 2. Choose 2, 5 or 15 minutes under **Security → Security settings**. Enable verification per transfer, dual verification or the last-eight-character check there.
- Auto fees up to and including 0.3 WART are accepted regardless of transfer size or the ratio between node quotes. Higher auto fees pause sending. Higher custom fees require confirmation.
- Transfer limits and recipient lists are optional. Existing rules remain in effect. Encrypted backup export requires your wallet password. Revealing a private key and changing security settings require both system and wallet authentication.

Back up each account before installing. This community beta sends real WART on Legacy mainnet. The app is ad hoc signed and not notarized. Offline tests passed. Touch ID and live transfers have not been verified end to end.

## Download and install

[Beta 4.9 prerelease](https://github.com/AThunderA/wart-wallet-macos/releases/tag/v4.9.0-beta) · [Installation and verification](INSTALL.md) · [Security](SECURITY.md)

**Apple Silicon only.** The app is signed ad hoc and is not notarized. Gatekeeper may block this build. Review the installation notes before downloading.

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
dist/Wart.app/Contents/MacOS/Wart --test
```

Launching without `--test` uses the real local wallet directory under `~/Library/Application Support/WartLocal/`. Mainnet transfer and cross-wallet recovery have not been independently verified.

## Feedback

For ordinary bugs include your macOS version, steps and expected behavior. Never post passwords, private keys, wallet files, backups or identifying transaction records. Please report sensitive findings privately to the repository owner.

## Credits

[Warthog Core](https://github.com/warthog-network/core) · [Brand assets](https://github.com/warthog-network/brand-kit) · [libsecp256k1](https://github.com/bitcoin-core/secp256k1). Montserrat is included under the license in brand/OFL.txt. This project is independent of Warthog Network. No license for the original application code has been selected.
