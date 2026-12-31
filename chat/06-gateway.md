<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 6. Gateway

### 6.1 Service channel

Clients subscribe with core opcode 8 (core §10.3, §10.7.4) and service name `harmony-chat`, on
every server they hold a session with: each host in their space list and their provider. A
server MUST accept the subscription from any identified session that is not a BSAT session. The
subscription covers everything the device may see on that server; there are no per-channel
subscriptions.

After a successful Service Channel ACK, the server sends a `ready` dispatch (§6.3.1) before any
other `harmony-chat` event. The server closes the service channel (core opcode 8, `unsubscribe`)
when the session's token is invalidated or the device is retired.

### 6.2 Opcodes

All payloads in this namespace use `"n": "harmony-chat"`.

| op | Name | Direction | `d` |
|---|---|---|---|
| 0 | Dispatch | server → client | `{ "t": <event name>, "data": <object> }` |
| 1 | Command | client → server | `{ "t": <command name>, "data": <object> }` |
| 2 | Command Error | server → client | `{ "t": <command name>, "code": <error code, §5.1>, "message": string }` |

Example:

```json
{ "n": "harmony-chat", "op": 0, "s": 42,
  "d": { "t": "message.create", "data": { "id": "01JE7S00...", "channel_id": "01JE7R5C..." } } }
```

Unknown dispatch names MUST be ignored by clients. Unknown commands get Command Error
`UNSUPPORTED`. Invalid command payloads get Command Error `VALIDATION_FAILED` (the server does
not close the connection).

### 6.3 Dispatch events

Recipients: "viewers" are devices whose actor can view the channel (respecting the history
rule); "members" are devices of community members; "roster" are devices in `R(g)`.

A client is connected to several hosts and MUST keep their events apart. A community, channel, DM
or thread belongs to the host where the user joined or opened it, or that the provider's space list
or the group's home (§4.3.9) names; only without these to the first host that named it. A client
ignores an event that names an object of another host, also when it comes from the provider. In
`ready` and in lists it leaves out only the entry that clashes, never the community around it or
the rest of the answer. The parts of a community (roles, categories, emoji) are kept per host: two
hosts may use the same ID for them. Events marked *(provider)* below, and `status.update`, count only from the actor's
provider; `spaces.update` names other hosts' objects by design. `notification_settings.update`
comes from the host of the community or channel it is for.

#### 6.3.1 Session

| `t` | Recipients | `data` |
|---|---|---|
| `ready` | the subscribing device | `{ "fid", "session_id", "communities": [ { "community", "channels", "roles", "me": Member } ], "dms": [Channel], "read_states": [ReadState], "groups": [ { "group": Group, "member": bool } ], "presences": [Presence] }`. `"server"`: `{ "community_creation": {…as §3.1}, "can_create_community": bool }`. (v0.2, optional) `"limits": { "attachment_bytes": number }`, from every server: the largest attachment it takes, as ciphertext (§7). On a provider additionally `"profile"`, `"spaces"`, `"inbox_count"`. `presences` covers the caller itself, DM participants and, for communities with ≤ 1000 members, all online members. |

(v0.2) `limits` are those of the server that sends the `ready`, and hold for the conversations it
hosts, not for those of the actor's other servers. A changed setting applies from the next `ready`.
Without the field a client assumes the defaults of §7. A client SHOULD cap a named limit at what it
can hold, and MUST NOT allocate or read without bounds because of it.

#### 6.3.2 Community structure

| `t` | Recipients | `data` |
|---|---|---|
| `community.create` | creator's devices; a joining member's devices; members let back in by a change of the federation policy (§3.2.1); members of a community that opens again (§3.2.2) | `{ "community", "channels", "roles", "me" }` |
| `community.update` | members | Community |
| `community.remove` | the affected actor's devices | `{ "community_id", "reason": "left" \| "kicked" \| "banned" \| "deleted" \| "closed" \| "moved" }`. `moved`: the membership went to the account the actor moved to (§8.4). (v0.2) `closed`: an administrator of the host closed the community (§3.2.2); the actor stays a member, and a `community.create` follows if it opens again. |
| `channel.create` | members who can view it | Channel |
| `channel.update` | members who can view it (before or after) | Channel. Devices that lost view get `channel.delete` instead. |
| `channel.delete` | members who could view it | `{ "id", "community_id" }` |
| `role.create`, `role.update` | members | Role |
| `role.delete` | members | `{ "id", "community_id" }` |
| `member.add` | members | Member |
| `member.update` | members | Member |
| `member.remove` | members | `{ "community_id", "fid" }` |
| `member.timeout` | members | `{ "community_id", "fid", "until": ts? }` (v0.2, §2.14); `until` absent: cleared |

#### 6.3.3 Messages

| `t` | Recipients | `data` |
|---|---|---|
| `message.create` | viewers | Envelope |
| `message.update` | viewers | `{ "channel_id", "message_id", "edit": Envelope }` |
| `message.verification` | viewers | `{ "channel_id", "message_id", "verification" }`: the host resolved a message it had accepted as `degradedContinuity` (core §11.4); `verification` is `currentVerified` or `revoked`. |
| `message.delete` | viewers | `{ "channel_id", "id" }` |
| `attachment.delete` | viewers | (v0.2) `{ "channel_id", "message_id", "attachment_id" }`: the uploader deleted the file (§5.11.2); the message stays |
| `reaction.add` | viewers | `{ "channel_id", "message_id", "tag", "fid", "count", "envelope": Envelope }` |
| `reaction.remove` | viewers | `{ "channel_id", "message_id", "tag", "fid", "count" }` |
| `typing.start` | viewers (focused communities and DMs only, §6.5) | `{ "channel_id", "fid", "until": ts }` |
| `read_state.update` | the actor's other devices | ReadState |
| `read.update` (v0.2) | DM: devices of the other participants. Community channel: devices of other viewers that focus the community (§6.5), at most one per channel and actor per 2 s. Never while receipts are off (§2.10.1). | `{ "channel_id", "fid", "last_read_id": ULID?, "read_at": ts? }`; `null` retracts |
| `mention` | the mentioned actor's devices (also for channels in non-focused communities) | `{ "channel_id", "community_id", "message_id" }` |

#### 6.3.4 DMs, presence, inbox

| `t` | Recipients | `data` |
|---|---|---|
| `dm.create`, `dm.update` | participants (v0.2: accepted ones; `dm.create` also goes to a participant when they accept, §3.3.1) | Channel |
| `dm.remove` | the removed participant | `{ "id", "reason": "left" \| "removed" }` |
| `presence.update` | devices that share a focused community or a DM with the actor, and the actor's own devices | Presence (v0.2: with `custom_status` and `activity` when set, §2.19.3) |
| `status.update` (v0.2) | the actor's own devices | Status (§2.19.2; also while invisible) |
| `notification_settings.update` (v0.2) | the actor's own devices | `{ "scope": "community" \| "channel", "id", "level", "muted_until" }` (§2.21.3; `level` and `muted_until` both null when the setting was removed) |
| `inbox.item` (provider) | the actor's devices | inbox item (§5.13; v0.2: kind `dm` or `dm.request`, §3.3.1) |
| `spaces.update` (provider) | the actor's devices | `{ "items": [Space] }` |
| `profile.update` (provider) | the actor's devices | Profile (§2.8) |
| `device.add` (provider) | the actor's devices | `{ "session_id", "client_hint", "sign_in_method", "approver_session", "signed_in_at", "approved", "commitment", "link_proof" }` (labels informational, §4.2.7) |
| `device.remove` (provider) | the actor's devices | `{ "session_id", "client_hint" }` |
| `device.approved` (provider) | the actor's devices | `{ "session_id" }` (§4.2.7) |
| `device.request` (provider) | the actor's devices | `{ "session_id", "commitment", "link_proof" }` a waiting device offers itself (§4.2.7) |
| `device.verify` (provider) | the actor's devices | `{ "from", "session_id", "stage", "value" }` a step of a comparison code; for `session_id` (§4.2.7) |
| `device.reset` (provider) | the actor's devices | `{ "session_id" }` of the new root (§4.2.7) |

`sign_in_method` is `browser` (at the identity provider), `device_flow` (core §6.10, approved by
`approver_session`), `new_device_link` (a one-time link `approver_session` made),
`admin_link` (an administrator's one-time link for the user was outstanding) or `bot`. It is
the server's account and is shown as such.

#### 6.3.5 MLS and history

| `t` | Recipients | `data` |
|---|---|---|
| `mls.commit` | roster before and after the commit | `{ "group_id", "epoch": <new epoch>, "commit": b64u, "sender": { "fid", "session_id" }, "kind" }` |
| `mls.welcome` | each added device | `{ "id", "group_id", "epoch", "welcome": b64u }` |
| `mls.app_message` | named recipients | AppMessage (§5.10.3) |
| `mls.reconcile` | one leased device | `{ "lease_id", "group_id", "epoch", "expires_at", "add": [ { "fid", "session_id" } ], "remove": [ { "leaf_index", "fid", "session_id" } ], "rotate": bool }` |
| `mls.group_needed` | one leased device | `{ "lease_id", "kind", "community_id", "scope_id", "channel_id", "expires_at" }` |
| `mls.join_needed` | a device entitled to a group it is not in | `{ "group_id", "epoch" }` |
| `mls.key_packages_low` (provider) | the device | `{ "count" }` |
| `history.request` | candidate devices | `{ "request_id", "requester": { "fid", "session_id" }, "channel_id", "group_id": <current group to reply in>, "entries": [ { "group_id", "epoch" } ] }` |
| `history.update` | the requesting device | `{ "request_id", "fulfilled": [ { "group_id", "epoch" } ], "pending": number }` |

#### 6.3.6 Moderation

| `t` | Recipients | `data` |
|---|---|---|
| `report.create` | devices of members with `MODERATE_REPORTS` | Report |
| `report.update` | same | Report |
| `audit.create` | devices of members with `VIEW_AUDIT_LOG` | AuditEntry (§2.12, v0.2) |
| `automod.alert` | devices of members with `MODERATE_REPORTS` | `{ "community_id", "channel_id", "fid", "rule", "actions" }`: a host rule matched (§2.15a, v0.2) |
| `automod.rules_update` | viewers of the channel | `{ "channel_id", "envelope": Envelope? }` the new encrypted content rules (§2.15b, v0.2) |

#### 6.3.7 Emoji, stickers and pins (v0.2)

| `t` | Recipients | `data` |
|---|---|---|
| `emoji.create`, `emoji.update` | members | Emoji (§2.16.1) |
| `emoji.delete` | members | `{ "community_id", "id" }` |
| `sticker.create`, `sticker.update` | members | Sticker (§2.16.2) |
| `sticker.delete` | members | `{ "community_id", "id" }` |
| `pin.add` | viewers | `{ "channel_id", "message_id", "pinned_by", "pinned_at" }` (§2.17) |
| `pin.remove` | viewers | `{ "channel_id", "message_id", "by" }` |
| `webhook.create`, `webhook.update` | members with `MANAGE_WEBHOOKS` who view its channel | Webhook (§2.20.1; never the token) |
| `webhook.delete` | members with `MANAGE_WEBHOOKS` who view its channel | `{ "community_id", "id" }` |
| `commands.update` | members | `{ "community_id", "bot": FID, "commands": Command[] }` (§2.20.3, v0.2) |

#### 6.3.8 Threads (v0.2)

| `t` | Recipients | `data` |
|---|---|---|
| `thread.create` | viewers of the channel | Thread (§2.18.1; the per-member read fields are absent) |
| `thread.update` | viewers | Thread: a rename, archive, unarchive, lock, unlock or a new `auto_archive_minutes`. Sending a message to an archived thread unarchives it and sends this too. |
| `thread.delete` | viewers | `{ "id", "channel_id", "community_id" }` |
| `thread.read.update` (v0.2) | devices of the other viewers of the channel; never while receipts are off (§2.10.1) | `{ "thread_id", "channel_id", "fid", "last_read_id": ULID? }`; `null` retracts (§2.18.7) |
| `thread.read_state.update` | the member's own devices | `{ "thread_id", "channel_id", "last_read_id", "mention_count" }` (§2.18.7) |

Messages in a thread are announced with `message.create` as usual; the envelope carries
`thread_id` (§2.9.1). Hosts do not send `thread.update` when a thread merely reaches its
auto-archive time (§2.18.4); clients derive that from `last_activity_at`.

### 6.4 Ordering and delivery

- Core guaranteed delivery (core §10.4) applies to every dispatch: events reach the client in
  the order sent, and missed ones are replayed on resume.
- Per channel, `message.create` events are sent in id order.
- Per group, `mls.commit` events are sent in epoch order. The host never sends an envelope with
  epoch `e` to a device before the `mls.commit` (or `mls.welcome`) that brought that device to
  epoch `e`.
- `mls.*`, `history.*`, `message.*`, `reaction.*`, `community.*`, `channel.*`, `role.*`,
  `member.*`, `dm.*`, `report.*`, `audit.*`, `automod.*`, `emoji.*`, `sticker.*`, `pin.*` and `thread.*` events MUST NOT be collapsed or dropped in a `Resumed` replay.
  `typing.start` MAY be dropped and `presence.update`, `read_state.update` and `read.update` MAY be collapsed to
  the latest value per key (core §10.5).
- When a resume is refused (core close code `4010`), the client reconnects, resubscribes and
  rebuilds state: the new `ready`, then for each group `GET /mls/groups/{gid}/commits` from its
  own epoch, `GET /mls/welcomes`, `GET /mls/messages`, and for open channels
  `GET /channels/{cid}/messages?after=<last known id>`.
- MLS commits, welcomes and application messages are also available over HTTP, so a device
  that was offline for longer catches up without the gateway.

### 6.5 Commands

| `t` | `data` | Effect |
|---|---|---|
| `focus` | `{ "community_id": ULID? }` | Receive `typing.start` and `presence.update` for this community (one at a time; `null` = none). DMs are always focused. |
| `presence.set` | `{ "status": "online" \| "idle" \| "dnd" \| "invisible" }` | Sets this connection's status (§2.10); a new connection has none, so clients send it after every `ready` and resume. The actor's status on a host is the most active status of its connections that have one (`online` > `dnd` > `idle`), or `offline` if all are `invisible` or there are none. |

Typing is sent over HTTP (§5.8) so it shares the permission checks of the REST API.
