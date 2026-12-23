<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.6 History keys

#### 4.6.1 Derivation

When a member processes a commit (or Welcome, or its own external join) that puts group `g` in
epoch `e`, it immediately derives and stores the scope history secret:

```
SK(g, e) = MLS-Exporter("harmony-chat.v0 history", "", 32)        // RFC 9420 §8.5, epoch e of g
```

Per-channel history key:

```
CK(c, g, e) = HKDF-Expand-SHA256(PRK = SK(g, e),
                                 info = "harmony-chat.v0 channel" || 0x00 || ASCII(channel_id),
                                 L = 32)
```

`CK(c, g, e)` encrypts all content of channel `c` sent in epoch `e` of group `g` (§4.7). For
`dm` and `personal` groups, `c` is the DM channel id, or the literal string `personal`.

Every epoch has fresh keys, so keys rotate on every membership change (including every
removal) and on every periodic update (§4.4.8). A removed device can derive nothing after its
removal.

#### 4.6.2 Storage format

Clients store history keys in an encrypted local store (IndexedDB on the web, a file in the
app data directory natively), encrypted at rest with the device's local storage key, and copy
them to the vault (§4.9). Each entry:

```json
{ "group_id": "<b64u>", "epoch": 17, "channel_id": null, "key": "<b64u 32 bytes>",
  "source": "derived", "added_at": 1764720000000 }
```

In vault records, and likewise in `device_sync` (§4.6.5), the first entry of each group carries
the group's `home` (§4.3.9) when the device knows it. A receiver takes it for a group whose home
it does not know. Older clients omit and ignore it.

`channel_id` `null` means the entry holds `SK(g, e)`; otherwise it holds `CK(channel_id, g, e)`.
`source` is `derived`, `shared`, `vault` or `device_sync`. Clients look up `CK` first and derive
it from `SK` when only that is present. Keys are never deleted while the client keeps the
channel's messages.

#### 4.6.3 Who may receive history

A member device may receive `CK(c, g, e)` for an epoch before it joined `g` if the actor has
`READ_MESSAGE_HISTORY` in `c`, if the channel's content in that epoch was created after the
actor's `joined_at` (members who were offline still get everything sent since they joined), or
if `c` is a DM. The host enforces
this (§3.4, §4.6.4); sharing devices trust the host's routing. Among members of one scope,
`READ_MESSAGE_HISTORY` is therefore enforced by the host, not cryptographically (§4.13).

Devices of the same actor always share all keys with each other (device sync).

#### 4.6.4 Requests

1. A client that needs keys lists the epochs that have content in a channel with
   `GET /channels/{cid}/key-epochs` and compares with its store.
2. It calls `POST /history/requests` with up to 1000 `(group_id, epoch)` entries for one
   channel. The host drops entries the actor may not receive (§4.6.3), and entries whose group
   is not the DM's or one of the channel's community, and returns them as `denied`; it records
   the rest.
3. The host sends `history.request` to up to 3 online candidate devices of the channel's current
   group `R(g_cur)`, preferring keepers, then the requester's own other devices, then devices
   whose leaf joined the group earliest. If no candidate is online, the request waits; whenever
   a device of `R(g_cur)` identifies on the gateway, the host forwards waiting requests to it.
   Requests expire after 30 days.
4. A candidate that holds some of the keys sends a `history_share` application message
   (§4.6.5) in the current epoch of `g_cur`, addressed to the requester's device only
   (`recipients`), via `POST /mls/groups/{gid}/messages` with `fulfills` listing the entries it
   covered. A candidate that holds none ignores the request. The candidate MUST check that
   `g_cur` belongs to the channel (§4.3.9) and that the requester is a member of it, and leaves
   out every key of a group whose home is not that of `g_cur`. If it does not know the home of a
   key's group, it shares the key only if it knows the channel's home and that is the one of
   `g_cur`: `CK` is bound to the channel's id, but another host, or a community's channel, could
   be given the id of a DM.
5. The host forwards the share only to the named recipient, marks entries fulfilled, and emits
   `history.update` to the requester. Unfulfilled entries remain pending for other devices.
6. The requester takes only keys it asked for, and holds a received key as a candidate until an
   envelope of that `(c, g, e)` decrypted with it and passed every check of §4.8 and §4.10.
   Until then it does not share, sync or back it up.

A stored key can be wrong, and a member can send a false one, so a client MAY hold several keys
for one `(c, g, e)` and MUST NOT remove a confirmed key because another one decrypted
something. It tries all of them. It bounds the candidates it keeps from other members. When none
opens an envelope:

- If it holds the key it derived from its own membership in that epoch, the envelope is invalid.
- Otherwise it requests the entry again, with growing pauses (a minute to an hour). When a device
  answers with a key the client already had, that envelope is no reason for another request.

Clients encrypt only with the key exported from their own group in its current epoch, never with a
stored one, and not while the host's answer to an external join is unknown (§4.4.5).

A key from the vault or a device sync MUST NOT be used, shared, synced or backed up while its epoch is
the one the device's group is in, or a later one: only the group tells the keys of these epochs, and a
stolen device could send keys for epochs to come. (At the group's own epoch one exception is allowed: a
received key that already opened an envelope that passed every check may still be used to read.) A client
MAY keep such a key, and use it like any other once its group is past the epoch, for example after a
resync (§4.4.7) that skipped it. Where the client derived the key itself, that one counts, whichever came
first; a received key that differs is not shared, synced or backed up.

Clients request automatically: on joining a community, all key epochs of channels they can
read (newest first); when opening a channel, the epochs of the loaded page first.

#### 4.6.5 Application messages

All MLS application messages are `PrivateMessage`s whose plaintext is UTF-8 JCS JSON with a
`context` of `harmony-chat.v0.app` and a `type`. MLS authenticates the sender; the receiver
MUST check the sender is a valid member and is allowed to send that type.

`history_share` (any member to the named recipient):

```json
{ "context": "harmony-chat.v0.app", "type": "history_share", "request_id": "01JE...",
  "keys": [ { "channel_id": "01JE7R5C...", "group_id": "<b64u>", "epoch": 12, "key": "<b64u>" } ] }
```

At most 1000 keys per message; each is a `CK` (never an `SK`, so that only the requested
channel is opened).

`device_sync` (between devices of the same actor, personal group only):

```json
{ "context": "harmony-chat.v0.app", "type": "device_sync", "part": 0, "last": false,
  "vault": { "vault_id": "01JE...", "key": "<b64u 32 bytes>" },
  "keys": [ { "group_id": "<b64u>", "epoch": 12, "channel_id": null, "key": "<b64u>" } ] }
```

Sent in parts of at most 1000 keys, `vault` only in part 0. Receivers MUST check the sender's
credential FID equals their own, and that the sender is approved (§4.2.7) at the moment they open
the message. A device clears what it owes the others only when the host has taken the messages.

(v0.2) Part 0 may also carry `"request_key": { "key_id": "01JE...", "public": "<b64u>", "private": "<b64u>" }`, the
DM request key (§4.3.8). The same object in an application message `{ "type": "request_key",
"request_key": {...} }` to the personal group distributes a new or rotated key; receivers check
the sender as for `device_sync`.

`revocation` (any member to the group) carries a revocation of the sender's own actor or another's
(§4.2.7): `{ "type": "revocation", "revocation": {...}, "approvals": [ {...} ] }`. `approvals` leads
from the root to the signer of the revocation: the `root` statement first, then each approval by the
key the one before it names, the last one naming the signer; 1 to 32 statements, 512 KiB for the whole
message. Whoever sent it, it is only a reason to ask the actor's provider, and is not pinned (§4.2.7,
"Getting a revocation to others").

`vault_key` (between devices of the same actor, personal group only) hands on a new vault key
(§4.9.4): `{ "type": "vault_key", "vault": { "vault_id", "key" } }`. Receivers check the sender as for
`device_sync`, and take the key only if its approver key is approved.

A receiver ignores an application message of a `type` it does not know.

Because MLS application messages that are routed to one recipient are skipped by other members,
sending devices MUST NOT send more than 500 targeted application messages in one epoch of a
group (the sender ratchet forward distance is 1000). Shares beyond that wait for the next epoch.

#### 4.6.6 Keeper

A keeper is a device that is always online and answers history requests quickly, so that
history is available even when no member is online. It is a normal device of a normal actor:

- any device of a member with `READ_MESSAGE_HISTORY` (for example the owner's desktop) can be
  marked as keeper in its settings (`PUT /me/devices/{session_id}`, `keeper: true`), or
- an automated actor (§4.12) running the headless `harmony-keeper` client on a machine the
  community owner controls, invited to the community like a bot.

The host MUST NOT run a keeper inside the server process, and the default deployment MUST NOT
start one: a keeper on the host's machine gives the host operator every key. Hosts prefer
keepers when routing requests and leases. A keeper needs no other setup.
