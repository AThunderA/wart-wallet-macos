# Installing Beta 4.9 on Apple Silicon

This is an unofficial, unaudited wallet for **WART Legacy mainnet**. Test with a new disposable account. Do not import valuable keys. This beta is signed ad hoc, lacks Apple notarization and may be blocked by Gatekeeper.

1. Download [Wart-Beta4.9-arm64.zip](https://github.com/AThunderA/wart-wallet-macos/releases/download/v4.9.0-beta/Wart-Beta4.9-arm64.zip) and [SHA256SUMS.txt](https://github.com/AThunderA/wart-wallet-macos/releases/download/v4.9.0-beta/SHA256SUMS.txt) from this repository's [prerelease](https://github.com/AThunderA/wart-wallet-macos/releases/tag/v4.9.0-beta).
2. In Terminal, from the folder containing both files, run the following command.

```sh
shasum -a 256 -c SHA256SUMS.txt
```

Expect `Wart-Beta4.9-arm64.zip: OK`. Stop if the check fails. A matching hash verifies file integrity only. It does not authenticate the publisher.

3. Back up each account separately before updating. Quit any running copy of Wart. Unzip the archive and drag Wart.app into Applications.
4. Launch Wart from Applications. macOS may block the app. Review [Apple's guidance](https://support.apple.com/en-us/102445). Only if you independently trust this build and the warning concerns an unidentified developer or missing notarization, macOS may offer **System Settings → Privacy & Security → Open Anyway** after the first attempt. Do not disable Gatekeeper. Stop if macOS reports malware, damage or tampering.
5. Create a disposable account, save an encrypted backup offline, and use Verify backup to check the derived address. Keep the password separately. Never share a key, password, wallet file or backup.

## Operational limits

- Apple Silicon only. Compatibility with older macOS versions is unverified. No Intel build.
- Balances use public nodes by default. Auto fees are checked twice. Review the recipient, fee and total independently. Max only fills the amount field.
- If submission times out, use Check pending and verify on chain before taking any further action. Do not delete pending files or resend from another wallet.
- Each account needs separate backups. Old backups remain usable with their original passwords. Local transfer rules and pending records do not travel with backups.
- Removing the app does not erase accounts in `~/Library/Application Support/WartLocal/`. Never delete this folder to troubleshoot.
