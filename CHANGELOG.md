## 5.1.1 beta

Ship a ZIP without Finder metadata. Verify strict signing after extraction and copying. Add an offline `--check-install` mode that exits before opening wallet files.

## 5.1 beta

Recover interrupted password changes on startup and preserve transfer rules. Correct pending transfers and new account balances. This cannot repair accounts already split by an older version. Apple Silicon only. Ad hoc signed, not notarized. Offline tests passed. Native UI and Touch ID remain unverified.
## macOS Beta 5.0 · Apple Silicon

- Review the amount, network fee and total. If the automatic fee changes, review the updated total again before signing.
- See a receipt with a copyable transaction ID. While unlocked, the wallet checks pending transfers across two nodes and shows progress up to 2/2. If the result is unknown, check the transaction before retrying. Do not resend.
- Auto-lock measures inactivity. Choose 2, 5 or 15 minutes under **Security → Security settings**. The default is 15 minutes.
- For Touch ID approval, enable both Touch ID and **Verify each transfer**. Dual verification still requires system authentication and the wallet password.
- **Quick send remains enabled by default.** Anyone who can access an unlocked session can confirm a payment. Automatic fees above 0.3 WART pause sending.

Back up each account before updating. Use a disposable test account. This unofficial wallet sends real WART on Legacy mainnet. It is ad hoc signed, unaudited and not Apple-notarized. Gatekeeper may block it. Offline tests and strict signature checks passed. End-to-end GUI, Touch ID and mainnet transfers remain unverified.

## macOS Beta 4.9 · Apple Silicon

- Unlock with your wallet password or enable Touch ID on a supported Mac. New and changed passwords require at least 8 characters. Existing passwords still work.
- **Quick send is on by default, including after an upgrade.** Confirm the recipient and total to send. Anyone with access to the unlocked wallet can send during the session. The signing key stays in memory for quick sends.
- The default lock timer is now 15 minutes from unlock, up from 2. Choose 2, 5 or 15 minutes under **Security → Security settings**. Enable verification per transfer, dual verification or the last-eight-character check there.
- Auto fees up to and including 0.3 WART are accepted regardless of transfer size or the ratio between node quotes. Higher auto fees pause sending. Higher custom fees require confirmation.
- Transfer limits and recipient lists are optional. Existing rules remain in effect. Encrypted backup export requires your wallet password. Revealing a private key and changing security settings require both system and wallet authentication.

Back up each account before installing. This community beta sends real WART on Legacy mainnet. The app is ad hoc signed and not notarized. Offline tests passed. Touch ID and live transfers have not been verified end to end.
