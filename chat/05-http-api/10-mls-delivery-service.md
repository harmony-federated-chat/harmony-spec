<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.10 MLS delivery service

#### 5.10.1 Key packages and devices (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /mls/key-packages` | Own | `{ "key_packages": [b64u], "last_resort": b64u? }` → `{ "count": number }` |
| `GET /mls/key-packages/count` | Own | → `{ "count": number, "last_resort": bool }` for the calling device |
| `POST /mls/key-packages/claim` | S | `{ "fid": FID, "session_ids": string[]? }` → `{ "items": [ { "session_id", "key_package": b64u } ] }` |

Key packages are TLS-serialized `MLSMessage`s of type `key_package`, b64u-encoded. The provider
MUST validate each uploaded key package (signature, ciphersuite, lifetime, credential per
§4.2.4 with the credential's session equal to the uploading session) and reject the batch with
`VALIDATION_FAILED` otherwise. Claim returns one key package per active approved (§4.2.7) device
of `fid` (or the listed ones), deletes non-last-resort packages it returns, and emits `mls.key_packages_low` to
a device whose count drops below 20. Claims are rate-limited per caller (§7).

#### 5.10.2 Device directory (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /mls/devices/{fid}` | S | → `{ "items": [ { "session_id", "client_hint", "keeper": bool, "approved": bool } ] }` active devices of a local actor; an unapproved one also has `sign_in_method`, `approver_session`, `signed_in_at`, `commitment` and `link_proof` (§4.2.7). For anybody but that actor, `client_hint` is null and those further fields are left out |
| `PATCH /me/devices/{session_id}` | Own | `{ "keeper"?: bool, "client_hint"?: string }` → device |

#### 5.10.3 Groups (host or provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /mls/groups` | S | `?community_id=` optional → `{ "items": [ { "group": Group, "member": bool } ] }` groups the device is entitled to on this server |
| `POST /mls/groups` | S | `{ "group_id": b64u, "lease_id": string, "group_info": b64u }` → Group |
| `GET /mls/groups/{gid}` | S, entitled | → Group |
| `GET /mls/groups/{gid}/group-info` | S, entitled | → `{ "epoch", "group_info": b64u }` |
| `POST /mls/groups/{gid}/commits` | S | CommitRequest → `{ "epoch": number }` (the new epoch) |
| `GET /mls/groups/{gid}/commits` | S, entitled or in `R(g)` | `?after_epoch=N&limit` (≤ 100) → `{ "items": [ { "epoch", "commit": b64u, "sender": { "fid", "session_id" }? } ], "next" }` |
| `POST /mls/groups/{gid}/stale-leaves` | S, in `R(g)` | `{ "leaf_indices": number[] }` → 202 |
| `GET /mls/welcomes` | S | → `{ "items": [ { "id", "group_id", "epoch", "welcome": b64u } ] }` for the calling device |
| `DELETE /mls/welcomes/{id}` | S | → 204 |
| `POST /mls/groups/{gid}/messages` | S, in `R(g)` | AppMessageRequest → `{ "id": ULID }` |
| `GET /mls/messages` | S | `?after=<id>` → `{ "items": [AppMessage], "next" }` pending application messages for the device |
| `DELETE /mls/messages/{id}` | S | → 204 (acknowledge) |

Group:

```json
{ "group_id": "<b64u>", "kind": "scope", "community_id": "01JE...", "scope_id": "<b64u>",
  "channel_id": null, "fid": null, "epoch": 17, "archived": false, "created_at": 1764720000000 }
```

`POST /mls/groups` is accepted only with a lease from `mls.group_needed`; the host checks the
GroupInfo is epoch 0, has exactly one leaf (the caller's device, valid credential), and carries
a `harmony_group` extension matching the lease.

CommitRequest:

```json
{ "epoch": 16, "kind": "reconcile", "lease_id": "01JE...",
  "commit": "<b64u MLSMessage PublicMessage>", "group_info": "<b64u GroupInfo for the new epoch>",
  "welcome": "<b64u Welcome>" }
```

`kind` is `reconcile`, `external_join`, `resync` or `update`. `lease_id` is required for
`reconcile`. `welcome` is required when the commit adds members, otherwise `null`. Validation
per §4.4.4.

Welcomes are stored per added device (identified from the key package credentials) until
deleted or for 30 days. Commits are kept for at least 90 days (archived groups: until all
devices that were members have processed them or 90 days, whichever is later).

AppMessageRequest:

```json
{ "epoch": 17, "message": "<b64u MLSMessage PrivateMessage>",
  "recipients": [ { "fid": "bob@other.example", "session_id": "d4e5" } ],
  "history_request_id": "01JE...",
  "fulfills": [ { "channel_id": "01JE...", "group_id": "<b64u>", "epoch": 12 } ] }
```

`recipients` MUST be a non-empty list of devices in `R(g)`; v0.1 has no broadcast application
messages. `history_request_id` and `fulfills` are set only for `history_share`. AppMessage as
delivered: `{ "id", "group_id", "epoch", "sender": { "fid", "session_id" }, "message": b64u }`.
Pending application messages are kept until acknowledged or 30 days.

#### 5.10.4 History requests (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /history/requests` | S | `{ "channel_id": ULID, "entries": [ { "group_id", "epoch" } ] }` (≤ 1000) → `202 { "request_id", "accepted": [...], "denied": [...] }` |
| `GET /history/requests/{id}` | S, requester | → `{ "request_id", "pending": [...], "fulfilled": [...], "expires_at": ts }` |

#### 5.10.5 Personal group (provider)

The personal group uses the group routes on the provider with `kind: "personal"`. Only the
actor's own devices are entitled.

#### 5.10.6 Retiring devices (host and provider)

`POST /me/devices/{session_id}/retire` (S, same actor; on a host or the provider) → 204.

Any session of an actor may retire any session of the same actor. Clients call this on every
host in their space list and on the provider when a session ends (logout, or revoked from
another device via "That wasn't me" or the session list). The server removes the device from
every `D(g)` at once and invalidates its FSAT. Hosts also learn of revocations on their own
through core §9.7 status checks (§3.2), so a missed retire call only delays removal.

#### 5.10.7 Device approvals (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /approvals/{fid}` | none | → `{ "items": [ApprovalStatement \| Revocation], "revocations": true }` the statements of a local actor from its newest root on, oldest first; `revocations` says that the provider takes them (§4.2.7) and is missing at older ones; `NOT_FOUND` for other actors |
| `POST /me/approvals` | Own | `{ "statements": [ApprovalStatement \| Revocation], "reset"?: bool, "freeze"?: ULID }` → `{ "approved": [session_id], "root": b64u }` |
| `POST /me/approvals/request` | Own | `{ "commitment": b64u, "link_proof"?: b64u }` → `{}`; stored on the caller's device, emits `device.request` |
| `POST /me/approvals/verify` | Own | `{ "session_id", "stage": "nonce" \| "reveal", "value": b64u }` → `{}`; emits `device.verify` to the actor's devices |

`GET` needs no authentication: members on any server verify the statements themselves
(§4.2.7). On `POST` the provider MUST check that every statement is for the caller's actor
(`VALIDATION_FAILED`) and that, evaluated together with the stored ones, each takes effect
(`SIGNATURE_INVALID` otherwise). It knows which statement came first, so it evaluates with the stored
revocations in force as pinned (§4.2.7). It MUST refuse a statement whose `issued_at` is more than
24 hours ahead of its clock (`VALIDATION_FAILED`), and more than 700 approvals since the newest root,
or approvals since then of more than 6 MiB together (`LIMIT_REACHED`; revocations are not
counted, so taking a device away stays possible). A `root` when the actor has one needs `reset: true`
(`ALREADY_EXISTS` otherwise). The provider stores all statements of a request or none.

Every `POST /me/approvals` is a sensitive action (core §6.6), whatever `via` says, except for:

- a request with the actor's first `root`, and the other statements in it;
- a `device` statement for the caller's own session, signed by an approved vault approver key;
- a `device` statement for a session that the provider's own records show was let in by the caller's
  session (device flow, new-device link);
- a `vault` statement signed by an approved key if no vault approver key is approved. Also if some are,
  but the actor has no frozen vault, the vault in use has no approved approver key, and none was stored
  since it was made: the one before was deleted then, which was confirmed. With a frozen vault that does
  not follow, as its successor is made without a deletion;
- a revocation that names no other keys than the caller's own, those of sessions that have ended, and
  those that an earlier revocation in force names already, if its `keep` has every statement by each key
  it names that still counts: approvals, the `vault` statement, and revocations that are not
  superfluous. Without one of them it takes away more than it names: somebody could so make the backup
  key count for nothing and then register one of their own as the first. Here a session has ended also
  if its certificate has expired and it cannot be used any more, unlike for a client (§4.2.7): signing it
  out would need no step-up, either. `keep` MAY list superfluous ones as well; the provider MUST NOT
  demand them, as clocks that differ a little would then stop a sign-out.

None of these exceptions holds for a request after which a vault approver key that was approved is not
approved any more, however that comes about. Without one that counts, any session could register a key
of its own as the first.

In each of these cases the key in a `root` or `device` statement MUST be that of a valid ID-Cert of the
session it names; otherwise the request is a sensitive action like any other. The statement makes the
key an approver, and a session has its certificate before it can make this request.

One key MUST NOT be both a device's and a vault approver key. A new `root` or `device` statement for a key
that a `vault` statement names, stored or in the same request, is refused, and so is a `vault` statement
for a key that a `root` or `device` statement names (`VALIDATION_FAILED`, also with the step-up). Every
approved device knows the vault approver key: it could get a certificate for it, make it the key of a
session and then revoke it as that.

A `vault` statement for a key that was ever revoked, also under an earlier root, is refused with
`VAULT_REPLACED`. `freeze` names the vault whose approver key the request revokes (§5.14). A request with
a revocation and a `vault` statement is refused with `STALE_APPROVALS` if more than one vault approver
key would be approved after it: two devices that report different losses at the same moment would
otherwise leave two.

If a key signed something after the client read the list, a sign-out needs the step-up for that. The
client then MUST read the list again; if it has changed, it signs a new revocation that keeps the rest,
too, and sends that once before it treats the sign-out as not confirmed.

A statement that is stored already is accepted again and changes nothing, also a revocation that is
superfluous by now.

A revocation MUST take an approval away and MUST NOT leave the caller unapproved, unless the caller
revokes itself (`VALIDATION_FAILED`). Without any pins, the statements MUST give the same result as with
them: a revocation that does not `keep` an earlier one in force would undo it for whoever comes later,
and is refused with `STALE_APPROVALS`. The client then fetches the statements again and signs a new
one. The provider refuses one that does not fit the limits of §4.2.7 (`LIMIT_REACHED`). It checks that
before anything else about the statements, since beyond the limits none takes effect. It keeps serving
superfluous ones. With storing one it ends the sessions of the device keys that were not revoked before,
as a sign-out does: certificates, devices, the DM request key (§4.3.8) and `device.remove`. If the caller revoked itself, its own session ends too.
Clients drop statements in the list that they do not know.

The provider relays `request` and `verify` values without interpreting them (§4.2.7). The provider then sets the devices' approval, emits
`device.approved` (and `device.reset` for a new root, §6.3.4), and reconciles the actor's
groups. At most 50 statements per request; rate-limited per actor (§7).
