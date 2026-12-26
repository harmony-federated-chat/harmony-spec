<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.7 Content encryption

#### 4.7.1 Envelope content

For an envelope in channel `c`, group `g`, epoch `e`:

```
key        = CK(c, g, e)
nonce      = 24 random bytes
aad        = UTF-8 JCS of { "context": "harmony-chat.v0.aad", "channel_id", "kind",
                            "target_id", "author", "session_id", "group_id", "epoch",
                            "client_ref" }   // values equal the envelope fields
plaintext  = UTF-8 JCS of { "payload": <Payload>, "signature": <b64u> }  (§4.8.2)
             followed by 0x00 bytes up to the next multiple of 256 bytes
ciphertext = XChaCha20-Poly1305(key, nonce, aad, plaintext)
```

Receivers strip trailing `0x00` bytes before parsing (JCS output never ends in `0x00`).

#### 4.7.2 Choice of AEAD

XChaCha20-Poly1305 (draft-irtf-cfrg-xchacha) with random 192-bit nonces is used for all
non-MLS encryption: random nonces are safe at any message volume under one key, it is fast and
constant-time in software (WASM has no AES instructions), and the RustCrypto
`chacha20poly1305` crate already comes with openmls's RustCrypto provider.

#### 4.7.3 Attachments

Per file, the sender generates a random 32-byte `key` and 15-byte `nonce_prefix`. The plaintext
is split into chunks of `chunk_size` = 65536 bytes (the last may be shorter, and an empty file
is one empty chunk). Chunk `i` (from 0) is encrypted as:

```
nonce_i = nonce_prefix || u64_be(i) || (0x01 if last chunk else 0x00)      // 24 bytes
ct_i    = XChaCha20-Poly1305(key, nonce_i, aad = "", chunk_i)
blob    = ct_0 || ct_1 || ... || ct_n
```

The last-chunk flag prevents truncation. `sha256` in the AttachmentRef is over `blob`. The
receiver checks `sha256` before decrypting, then decrypts chunk by chunk (streaming).
Thumbnails, embed images and the pictures of emoji use the same scheme with their own keys; the
latter are padded first (§2.16.6).

#### 4.7.4 Reactions

So that the host can count reactions per emoji without knowing the emoji:

```
tag_key      = HKDF-Expand-SHA256(CK(c, g_t, e_t), "harmony-chat.v0 reaction", 32)
reaction_tag = first 16 bytes of HMAC-SHA256(tag_key, UTF-8 JCS(emoji object))
```

where `(g_t, e_t)` are the target message's group and epoch. For a custom emoji (§2.16.4) the
tag is computed over `{"custom":{"id":<id>}}`, without the name; for one that comes with a picture
(§2.16.6) over `{"custom":{"digest":<digest>,"id":<id>}}`, with the picture's `digest`. So two
people count as the same reaction only if they see the same picture: nobody can put another picture
under an `id` and collect the reactions of others. Every member who can read the
target computes the same tag for the same emoji. The reaction envelope itself is encrypted with
the current epoch key like any envelope. The host stores one reaction per `(message, tag,
actor)` and returns counts per tag with one sample envelope (§2.9.1).
