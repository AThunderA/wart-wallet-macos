# Installing Beta 5.0 on Apple Silicon

This is an unofficial, unaudited wallet for **WART Legacy mainnet**. Test with a new disposable account. Do not import valuable keys. This beta is signed ad hoc, lacks Apple notarization and may be blocked by Gatekeeper.

1. Download the [corrected DMG](https://github.com/AThunderA/wart-wallet-macos/releases/download/v5.0.0-beta/Wart-Beta5.0-arm64-fixed.dmg) or the [ZIP](https://github.com/AThunderA/wart-wallet-macos/releases/download/v5.0.0-beta/Wart-Beta5.0-arm64.zip) and [SHA256SUMS.txt](https://github.com/AThunderA/wart-wallet-macos/releases/download/v5.0.0-beta/SHA256SUMS.txt). Discard any earlier 5.0 DMG without the `-fixed` suffix.
2. In the download folder, check the file you chose. For the ZIP, replace the DMG filename below with `Wart-Beta5.0-arm64.zip`.

```sh
grep -F '  Wart-Beta5.0-arm64-fixed.dmg' SHA256SUMS.txt | shasum -a 256 -c -
```

Continue only if the chosen filename is followed by `OK`. This checks file integrity only.

3. Back up each account separately before updating. Quit any running copy of Wart. Open the DMG or unzip the archive and drag Wart.app into Applications.
4. Launch Wart from Applications. macOS may block the app. Review [Apple's guidance](https://support.apple.com/en-us/102445). Only if you independently trust this build and the warning concerns an unidentified developer or missing notarization, macOS may offer **System Settings → Privacy & Security → Open Anyway** after the first attempt. Do not disable Gatekeeper. Stop if macOS reports malware, damage or tampering.
5. Create a disposable account, save an encrypted backup offline, and use Verify backup to check the derived address. Keep the password separately. Never share a key, password, wallet file or backup.

## Operational limits

- Apple Silicon only. Compatibility with older macOS versions is unverified. No Intel build.
- Balances use public nodes by default. Auto fees are checked twice. Review the recipient, fee and total independently. Max only fills the amount field.
- If submission times out, use Check pending and verify on chain before taking any further action. Do not delete pending files or resend from another wallet.
- Each account needs separate backups. Old backups remain usable with their original passwords. Local transfer rules and pending records do not travel with backups.
- Removing the app does not erase accounts in `~/Library/Application Support/WartLocal/`. Never delete this folder to troubleshoot.
