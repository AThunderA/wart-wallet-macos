import Foundation
import CryptoKit
import LocalAuthentication
import Security

// Only opaque Secure Enclave key representations leave the hardware.
typealias HardwareKey = SecureEnclave.P256.KeyAgreement.PrivateKey
struct Record: Codable {
    let wrappedKey, peer, ciphertext: Data
}
enum Failure: Error { case unavailable }
func derive(_ key: HardwareKey, _ peer: Data, _ binding: Data) throws -> SymmetricKey {
    let publicKey = try P256.KeyAgreement.PublicKey(x963Representation: peer)
    let secret = try key.sharedSecretFromKeyAgreement(with: publicKey)
    return secret.hkdfDerivedSymmetricKey(using: SHA256.self, salt: binding,
        sharedInfo: Data("Wart local unlock v1".utf8), outputByteCount: 32)
}
func run() throws {
    let args = CommandLine.arguments
    let ctx = LAContext()
    guard args.count == 3, SecureEnclave.isAvailable,
          ctx.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error:nil),
          ctx.biometryType == .touchID else { throw Failure.unavailable }
    ctx.localizedReason = "Authorize WART wallet access for " + String(args[2].prefix(8))
    ctx.localizedFallbackTitle = ""
    ctx.touchIDAuthenticationAllowableReuseDuration = 0
    let binding = Data(args[2].utf8)
    let input = FileHandle.standardInput.readDataToEndOfFile()
    let output: Data
    switch args[1] {
    case "enable":
        guard let acl = SecAccessControlCreateWithFlags(nil,kSecAttrAccessibleWhenUnlockedThisDeviceOnly,
            [.privateKeyUsage,.biometryCurrentSet],nil) else { throw Failure.unavailable }
        let key = try HardwareKey(accessControl: acl, authenticationContext: ctx)
        let peer = P256.KeyAgreement.PrivateKey().publicKey.x963Representation
        let secret = try derive(key,peer,binding)
        guard let box = try AES.GCM.seal(input,using:secret,authenticating:binding).combined else {throw Failure.unavailable}
        output = try JSONEncoder().encode(Record(wrappedKey:key.dataRepresentation,peer:peer,ciphertext:box))
    case "open":
        let record = try JSONDecoder().decode(Record.self, from: input)
        let key = try HardwareKey(dataRepresentation:record.wrappedKey,authenticationContext:ctx)
        let secret = try derive(key,record.peer,binding)
        output = try AES.GCM.open(AES.GCM.SealedBox(combined:record.ciphertext),using:secret,authenticating:binding)
    default: throw Failure.unavailable
    }
    FileHandle.standardOutput.write(output)
}
do { try run() } catch { exit(1) }
