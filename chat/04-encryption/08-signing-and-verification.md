<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.8 Signing and verification

Every envelope carries two polyproto signatures by the sending session's identity key (core
§9.4): an outer one the host can verify, and an inner one inside the ciphertext.

#### 4.8.1 Outer signature

`signature` in the envelope is a hybrid signature (§4.2.6) over the JCS of:

```json
{
  "context": "harmony-chat.v0.envelope",
  "channel_id": "...", "kind": "...", "target_id": null,
  "author": "...", "session_id": "...", "cert_serial": "...",
  "group_id": "...", "epoch": 17, "nonce": "...",
  "ciphertext_sha256": "<b64u SHA-256 of the ciphertext bytes>",
  "client_ref": "...", "client_ts": 0,
  "attachment_ids": [], "mention_hints": null, "reaction_tag": null
}
```

All fields MUST be present (with `null` where empty). The host MUST verify it per core §9.5.1
before accepting the envelope, and MUST only accept envelopes whose evaluation result is
`currentVerified` (core §9.5.3). v0.1 hosts MUST NOT accept or relay content in the
`degradedContinuity` state.

The outer signature satisfies core §9.5.1 (servers verify message signatures) and makes
re-signing on migration possible without decrypting (§8).

#### 4.8.2 Inner signature

The encrypted plaintext is `{ "payload": P, "signature": S }` where `S` is a hybrid signature (§4.2.6) by the same
identity key over JCS(`P`), and `P` is:

```json
{
  "context": "harmony-chat.v0.content",
  "channel_id": "...", "kind": "message", "target_id": null,
  "author": "...", "session_id": "...", "cert_serial": "...",
  "client_ref": "...", "client_ts": 0,
  "body": { }
}
```

Receivers MUST check that `P`'s `channel_id`, `kind`, `target_id`, `author`, `session_id`,
`cert_serial`, `client_ref` and `client_ts` equal the envelope's, and that `S` verifies with the
ID-Cert identified by `author`, `session_id` and `cert_serial`. The inner signature is what makes
moderation reports verifiable (§4.11): it proves the author wrote exactly this content for
this channel.

#### 4.8.3 Verification states

Clients evaluate each envelope to one core §9.5.3 state, using both signatures and the
certificate cache (core §9.6, §9.7):

| State | Client behaviour |
|---|---|
| `currentVerified` | Show normally. |
| `historicallyVerified` | Show normally (old messages; the author's cert may have expired since). |
| `rejected` | Do not show the message. Log it locally. Hosts should never relay such content. |
| `revoked` | Show only if `created_at` is before the revocation time (as `historicallyVerified`); otherwise do not show. |

`degradedContinuity` cannot occur in v0.1 (§4.8.1). A signature check that cannot be done yet
(cert fetch failing) is retried per core §9.6 and the message is held in the pending state
(§4.10) until a final state is known.
