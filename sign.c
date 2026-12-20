#include <secp256k1_recovery.h>
#include <stdlib.h>
#include <string.h>
int wart_sign(const unsigned char *key,const unsigned char *hash,unsigned char *out){
    secp256k1_context *ctx=secp256k1_context_create(SECP256K1_CONTEXT_NONE);
    unsigned char seed[32]; arc4random_buf(seed,sizeof(seed));
    secp256k1_ecdsa_recoverable_signature sig;
    secp256k1_pubkey pub, recovered;
    int id=0;
    int ok=secp256k1_context_randomize(ctx,seed)
        && secp256k1_ec_pubkey_create(ctx,&pub,key)
        && secp256k1_ecdsa_sign_recoverable(ctx,&sig,hash,key,NULL,NULL)
        && secp256k1_ecdsa_recover(ctx,&recovered,&sig,hash)
        && !secp256k1_ec_pubkey_cmp(ctx,&pub,&recovered)
        && secp256k1_ecdsa_recoverable_signature_serialize_compact(ctx,out,&id,&sig);
    out[64]=id;
    secp256k1_context_destroy(ctx);
    return ok;
}
