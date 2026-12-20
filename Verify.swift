import Foundation
import LocalAuthentication
let ctx = LAContext()
let policy = LAPolicy.deviceOwnerAuthentication
guard ctx.canEvaluatePolicy(policy, error: nil) else {exit(2)}
if CommandLine.arguments.contains("--check"){exit(0)}
let reason = CommandLine.arguments.last ?? "WART"
ctx.evaluatePolicy(policy, localizedReason: reason) { ok,_ in exit(ok ? 0 : 1) }
RunLoop.main.run()
