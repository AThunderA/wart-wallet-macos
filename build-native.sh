set -eu
git clone https://github.com/bitcoin-core/secp256k1.git secp
git -C secp checkout --detach a660a4976efe880bae7982ee410b9e0dc59ac983
swiftc Verify.swift -o Verify
swiftc Touch.swift -o Touch
clang -dynamiclib -O2 -Isecp/include -Isecp/src -DENABLE_MODULE_RECOVERY=1 sign.c secp/src/secp256k1.c secp/src/precomputed_ecmult.c secp/src/precomputed_ecmult_gen.c -o signer.dylib
bash build.sh
