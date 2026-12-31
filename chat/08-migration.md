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
| `GET /migration/spaces` | S (new actor), at `from`'s home server | `?from=FID` → `{ "items": [ { "host", "id" } ], "statement": MoveStatement \| null }`: the communities of `from`'s space list and those on this server it is a member of, and the statement kept with the redirect. Only for the target of the confirmed redirect from `from`; every other caller gets the same `MISSING_PERMISSION`, whether or not `from` exists or redirects elsewhere. `from` of another server: `VALIDATION_FAILED`. |
| `POST /migration/memberships` | S (new actor) | `{ "from": FID, "statement": MoveStatement }` → `{ "communities": [ULID], "refused": [ULID] }`. The host requires a confirmed redirect (core §12.2.1) from `from` to the caller, checked with `from`'s home server (otherwise `MISSING_PERMISSION`), and the move statement below (otherwise `MOVE_NOT_PROVEN`, 403). The request names nothing to take over: the host moves what its own records say `from` has (memberships, roles, ownership, read states, timeouts), only where the caller is not a member yet and not banned. Communities whose federation policy shuts the caller's server out keep `from`'s membership and are listed in `refused`. |
| `GET /migration/resign` | S (new actor) | `?from=FID&limit` → message batches (§8.3) not yet re-signed, per core §12.3 |
| `POST /migration/resign` | S (new actor) | message batches → 204, or 400 listing rejected ids |

**Move statement.** A redirect is only the word of `from`'s home server. That `from` itself moves
is said by one of its **approved devices** (§4.2.7), which signs this when it starts the move,
following the DM request key statement (§4.3.8):

```json
{ "context": "harmony-chat.v0.account-move", "version": 1, "from": "alice@a.example",
  "to": "alice@b.example", "session_id": "s7f3a9c1", "serial": "1764720000",
  "issued_at": 1764720000000, "signature": "<b64u hybrid signature>" }
```

`signature` covers the JCS of the object without it; `issued_at` is in UNIX milliseconds. The
source sends it as `statement` with `PUT /redirect` (core §12.2.1); its server keeps it with the
redirect. A host MUST check that `from` and `to` are exactly the redirect's, that `issued_at` is
at most 30 days past and at most 5 minutes ahead, the signature against the certificate `serial`,
and that `session_id` is approved **with that certificate's key** in `from`'s approval statements,
asked of `from`'s provider with the pinned revocations applied (§4.2.7). Without an answer the
request fails; without an approval root it is `MOVE_NOT_PROVEN`. A client that finds no statement
tells the user to start the move again from the old account.

What remains: a home server cannot make an approval, but it can serve a **new root** (a reset,
§4.2.7) with a device of its own and sign a move with it. A host pins a root's date only once
the actor has revocations (§4.2.7), and a newer root is accepted even where one is pinned, so
hosts take such a move. This protects against anyone but a malicious home server of `from` and
the community's own host (which decides its memberships anyway); see
the threat model (§4.13).

**What moves.** Besides memberships, roles, ownership and read states, what restricts the member
personally goes along: channel overwrites of kind `member` that name `from` (one that names the
caller from before only adds its denies: its allows are removed, also where `from` has none),
server mute and deafen, and timeouts. Timeouts are **copied**: the caller gets them, also those
of communities `from` has left, and `from` keeps its own, so that it still has them should it
cancel the move and come back (§2.14). Asking again does not copy them into a community whose
membership has moved already. For each community the host writes a `member.move` audit entry
with the move itself, and sends `member.remove` for `from`, `member.add` for the caller,
`community.update` if the owner changed, `channel.update` for channels whose overwrites changed,
and `community.remove` with reason `moved` to `from`. A client keeps the space list entry on
`moved`, as on `closed`; leaving a community the account is no member of drops it.

These routes follow the core re-signing authorization; the core re-signing grant routes
(core API documentation) are used for step 1 of §8.2.

Portable history (community moves, personal archives, mirrors) continues in
[§8.5–§8.12](08b-portable-history.md). Importing history from other chat apps is out of scope.
