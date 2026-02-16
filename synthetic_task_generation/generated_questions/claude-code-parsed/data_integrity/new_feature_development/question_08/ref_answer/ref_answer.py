#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 8: Cryptographic Integrity

Answer Derivation:
    This question tests understanding of cryptographic integrity.
    Key aspects:
    1. HMAC implementation for authenticated integrity
    2. Key management for integrity keys
    3. Tamper-evident verification
    4. Sector binding to prevent block swapping attacks
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
```c
/*
 * crypto_integrity_init - Initialize cryptographic integrity context
 * @ctx: context structure
 * @key: master key for HMAC
 * @key_len: length of key
 *
 * Returns 0 on success, negative error code on failure
 */
int crypto_integrity_init(struct crypto_integrity_ctx *ctx,
                          const u8 *key, size_t key_len)
{
    if (!ctx || !key)
        return -EINVAL;

    if (key_len > HMAC_KEY_SIZE)
        return -EINVAL;

    memset(ctx, 0, sizeof(*ctx));

    /* Allocate HMAC transform */
    ctx->hmac_tfm = crypto_alloc_shash("hmac(sha256)", 0, 0);
    if (!ctx->hmac_tfm)
        return -ENOMEM;

    /* Copy master key */
    memcpy(ctx->master_key, key, key_len);

    /* Set key on transform */
    int ret = crypto_shash_setkey(ctx->hmac_tfm, ctx->master_key, HMAC_KEY_SIZE);
    if (ret) {
        crypto_free_shash(ctx->hmac_tfm);
        ctx->hmac_tfm = NULL;
        return ret;
    }

    ctx->blocks_verified = 0;
    ctx->tamper_attempts = 0;
    ctx->initialized = true;

    return 0;
}

/*
 * crypto_integrity_compute_hmac - Compute HMAC for block
 * @ctx: context structure
 * @sector: sector number (included in MAC to prevent block swapping)
 * @data: block data
 * @len: data length
 * @tag: output HMAC tag
 *
 * Returns 0 on success, negative error code on failure
 */
int crypto_integrity_compute_hmac(struct crypto_integrity_ctx *ctx,
                                  sector_t sector,
                                  const void *data, size_t len,
                                  u8 *tag)
{
    struct shash_desc desc;
    u64 sector_le;
    int ret;

    if (!ctx || !data || !tag)
        return -EINVAL;

    if (!ctx->initialized || !ctx->hmac_tfm)
        return -EINVAL;

    /* Copy key to descriptor */
    memcpy(desc.key, ctx->hmac_tfm->key, HMAC_KEY_SIZE);

    ret = crypto_shash_init(&desc);
    if (ret)
        return ret;

    /* Include sector number to prevent block swapping attacks */
    sector_le = sector;
    ret = crypto_shash_update(&desc, (u8 *)&sector_le, sizeof(sector_le));
    if (ret)
        return ret;

    ret = crypto_shash_update(&desc, (const u8 *)data, len);
    if (ret)
        return ret;

    return crypto_shash_final(&desc, tag);
}

/*
 * crypto_integrity_verify_hmac - Verify HMAC for block
 * @ctx: context structure
 * @sector: sector number
 * @data: block data
 * @len: data length
 * @stored_tag: stored HMAC tag to verify against
 *
 * Returns 0 if valid, -EBADMSG if tampered
 */
int crypto_integrity_verify_hmac(struct crypto_integrity_ctx *ctx,
                                 sector_t sector,
                                 const void *data, size_t len,
                                 const u8 *stored_tag)
{
    u8 computed_tag[HMAC_TAG_SIZE];
    int ret;

    if (!ctx || !data || !stored_tag)
        return -EINVAL;

    ret = crypto_integrity_compute_hmac(ctx, sector, data, len, computed_tag);
    if (ret)
        return ret;

    ctx->blocks_verified++;

    /* Constant-time comparison to prevent timing attacks */
    if (crypto_memneq(computed_tag, stored_tag, HMAC_TAG_SIZE)) {
        ctx->tamper_attempts++;
        return -EBADMSG;
    }

    return 0;
}

/*
 * crypto_integrity_cleanup - Clean up cryptographic integrity context
 * @ctx: context structure
 */
void crypto_integrity_cleanup(struct crypto_integrity_ctx *ctx)
{
    if (!ctx)
        return;

    if (ctx->hmac_tfm) {
        crypto_free_shash(ctx->hmac_tfm);
        ctx->hmac_tfm = NULL;
    }

    /* Clear sensitive key material */
    memset(ctx->master_key, 0, HMAC_KEY_SIZE);
    ctx->initialized = false;
}
```
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
