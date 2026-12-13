<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 8. Migration (core §12)

### 8.1 What a migration moves

- **Identity migration (core §12.2).** Community membership, roles, nickname and ownership are
  keyed by FID on the host. When an actor migrates, the new actor calls
  `POST /migration/memberships` (§8.4) on each host in the old actor's space list. The host
  transfers memberships, role assignments, ownership and read states from old to new FID, removes
  the old actor's devices from all groups, and adds the new actor's devices through
  reconciliation. The old FID keeps no membership.
- **Messages (core §12.3).** Messages stay on their host. Ownership moves by re-signing the outer
  signature (§8.2).
- **Data export (core §12.5, §12.7).** A host's export for an actor puts all envelopes the actor
  authored into `messages.p2mb` (§8.3). Envelopes stay encrypted; the actor's clients can decrypt
  them with the keys in their vault. Community messages cannot be imported elsewhere as the
  actor's own (they are tied to their community, core §12.1); a whole community moves with
  §8.7, and an actor takes what they could read as a personal archive (§8.9).
- **Provider data.** Profile, space list, blocks, inbox, vault records and key packages move by
  the client copying them to the new provider: vault records are copied as they are (they are
  already encrypted), new wrappers are created, and new key packages are generated for the new
  actor's devices. The personal group is recreated on the new provider.
- **MLS state** is never migrated. The new actor's devices are new MLS members; their history
  keys come from the vault, which the client copied.

### 8.2 Re-signing

Re-signing replaces the outer signature only:

1. The old actor authorizes re-signing on the host per core §12.1.1 and §12.3 (key trial for
   each key in `allowedResigningKeys`).
2. The new actor fetches batches of the old actor's envelopes (§8.3) and, for each, builds a new
   outer TBS (§4.8.1) with `author`, `session_id` and `cert_serial` of the new actor's current
   session, keeping all other fields, and signs it.
3. The host checks per core §12.3 that only `author`, `session_id`, `cert_serial` and `signature`
   changed (the ciphertext is identical, so the content is too), that the new key is allowed and
   the re-signing window has not expired, then stores the new variant next to the original.

The inner signature is not changed; re-encrypting is out of scope for v0.1. Clients display a
re-signed message under the new actor if the new outer signature verifies, the inner signature
verifies against the old actor's cert (as `historicallyVerified` or better), and the host returns
the variant (`resigned_from`, below). Envelopes served with a re-signed variant carry the extra
fields `"resigned_from": { "author", "session_id", "cert_serial", "signature" }` holding the
original outer signature data, so clients can verify the chain. The inner payload's `author`
check (§4.8.2) is then made against `resigned_from.author`.

### 8.3 Message batch format

Batches for re-signing (core §12.4.1) and `messages.p2mb` (core §12.7) use:

```json
[ { "id_cert": "<PEM of the ID-Cert that made the signatures>",
    "messages": [ { "signature": "<b64u outer signature>",
                    "content": { /* the outer TBS object of §4.8.1, plus "ciphertext": b64u
                                    and "id": ULID */ } } ] } ]
```

Returned re-signed batches use the same format with the new `id_cert` and signatures. The
`X-P2-Return-Body-Size-Limit` and `Retry-After` rules of core §12.4.2 apply.

### 8.4 Routes

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /migration/memberships` | S (new actor) | `{ "from": FID }` → `{ "communities": [ULID] }`. The host requires a confirmed redirect (core §12.2.1) from `from` to the caller, checked with `from`'s home server; otherwise `MISSING_PERMISSION`. |
| `GET /migration/resign` | S (new actor) | `?from=FID&limit` → message batches (§8.3) not yet re-signed, per core §12.3 |
| `POST /migration/resign` | S (new actor) | message batches → 204, or 400 listing rejected ids |

These routes follow the core re-signing authorization; the core re-signing grant routes
(core API documentation) are used for step 1 of §8.2.

Portable history (community moves, personal archives, mirrors) continues in
[§8.5–§8.12](08b-portable-history.md). Importing history from other chat apps is out of scope.
