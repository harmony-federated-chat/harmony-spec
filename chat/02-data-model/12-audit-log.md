<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.12 Audit log (v0.2)

The host records what members with moderation and administration rights do in a community, so
other administrators can see who changed what. Members with `VIEW_AUDIT_LOG` (and the owner and
`ADMINISTRATOR`) can read it; nobody else can, and nobody can edit or delete entries.

```json
{
  "id": "01JE9A00...",
  "community_id": "01JE7R2V...",
  "actor": "alice@example.org",
  "action": "member.ban",
  "target_type": "member",
  "target_id": "bob@other.example",
  "channel_id": null,
  "changes": { "delete_messages_seconds": 3600 },
  "reason": "spam",
  "created_at": 1764720000000
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | Assigned by the host; ascending in time. |
| `actor` | FID or `"system"` | Who acted. Members of other servers appear under their own FID (§3.2). `system` means the host acted by itself, for a rule of §2.15. |
| `action` | string | One of the actions below. Clients MUST show unknown actions generically. |
| `target_type` | string | `community`, `channel`, `role`, `member`, `invite`, `message`, `report`, `automod`, `emoji` or `sticker`. |
| `target_id` | string? | The id of the object (a FID for members, the invite code for invites), if it has one. |
| `channel_id` | ULID? | The channel the action concerned, if any. |
| `changes` | object? | What changed, by action (below). Never contains message content. |
| `reason` | string? | The reason the actor gave, ≤ 512 characters. |
| `created_at` | ts | Host clock. |

Actions and their `changes`:

| `action` | `target_type` | `changes` |
|---|---|---|
| `community.update` | `community` | `{ field: { "old", "new" } }` for `name`, `description`, `icon`, `federation_policy` |
| `community.transfer` | `community` | `{ "owner": { "old", "new" } }` |
| `channel.create`, `channel.delete` | `channel` | `{ "type", "name" }` |
| `channel.update` | `channel` | `{ field: { "old", "new" } }` for `name`, `topic`, `parent_id`, `slowmode_seconds` |
| `channel.overwrite_update` | `channel` | `{ "overwrites": { "old", "new" }, "inherit_overwrites": { "old", "new" } }` |
| `role.create`, `role.delete` | `role` | `{ "name" }` |
| `role.update` | `role` | `{ field: { "old", "new" } }` for `name`, `color`, `permissions`, `hoist`, `mentionable` |
| `member.role_update` | `member` | `{ "added": ULID[], "removed": ULID[] }` |
| `member.nick_update` | `member` | `{ "nick": { "old", "new" } }`, when someone else changes it |
| `member.persona_update` | `member` | `{ "persona": bool }` (the member set or cleared a persona; the persona itself is in the member object) |
| `member.kick` | `member` | |
| `member.move` | `member` (the old account; the actor is the new one) | `{ "fid": { "old", "new" }, "owner": { "old", "new" }? }` (§8.4) |
| `member.ban` | `member` | `{ "delete_messages_seconds" }` |
| `member.unban` | `member` | |
| `member.timeout` | `member` | `{ "until": ts? }`; `null` or absent clears the timeout (§2.14) |
| `voice.mute`, `voice.deafen`, `voice.move`, `voice.disconnect` | `member` | Defined by harmony-voice §2.5 (hosts that implement it). |
| `invite.create` | `invite` | `{ "channel_id", "max_uses", "expires_at" }` |
| `invite.revoke` | `invite` | |
| `message.delete` | `message` | `{ "author": FID }`; recorded only when a member other than the author deletes it |
| `emoji.create`, `emoji.delete` | `emoji` | `{ "name" }` (v0.2, §2.16) |
| `emoji.update` | `emoji` | `{ "name": { "old", "new" } }` |
| `sticker.create`, `sticker.delete` | `sticker` | `{ "name" }` |
| `sticker.update` | `sticker` | `{ field: { "old", "new" } }` for `name`, `description` |
| `message.pin`, `message.unpin` | `message` | `{ "author": FID }`; `channel_id` is set (§2.17) |
| `webhook.create`, `webhook.delete` | `webhook` | `{ "name" }`; `channel_id` is set (§2.20.1) |
| `thread.delete` | `thread` | `{ "name" }`; `channel_id` is set (§2.18.4) |
| `thread.lock`, `thread.unlock` | `thread` | `{ "name" }`; `channel_id` is set |
| `report.update` | `report` | `{ "status": "resolved" \| "dismissed" }`; the moderator's note is the `reason` |
| `automod.update` | `automod` | `{ "host_rules": bool, "client_rules": bool, "rules"? }`: which part changed. A host rule change carries the new rule set as `rules` (it is plaintext metadata); a content rule change (`channel_id` set) carries nothing of the rules, which are encrypted (§2.15b). |
| `automod.trigger` | `member` | `{ "rule", "actions" }`, with `actor` `system` and `channel_id` set: a host rule matched a message and its `alert` action ran (§2.15a). The target is the sender. |

Rules for the log:

- Only what the host already holds in plaintext is recorded. Names, topics, roles, permissions,
  bans and their reasons are plaintext on the host (§3.4), so their old and new values may
  appear. If a later version encrypts names and topics (Q5), the `changes` of those fields carry
  `{ "changed": true }` and no values. Message text, attachment data and reports' evidence never
  enter the log; a deleted message is identified by its id, channel and author.
- One request that changes several things records one entry per kind of change (a `PATCH` of
  a channel that renames it and changes its slow mode is one `channel.update` with two fields;
  one that also changes overwrites adds a `channel.overwrite_update`).
- Federation: actions are attributed to the FID of the member who acted, whatever server it is
  from. A moderator of server B acting in a community hosted on server A is in A's log under
  their B FID.
- Actions of members without the right to do them are refused and not recorded.
- Retention: entries older than the retention limit are deleted. The default is 90 days. A host
  MAY configure it (the reference server: `HARMONY_CHAT_AUDIT_RETENTION_DAYS`), but MUST NOT
  go below 7 days. Deleting a community deletes its log.
- Migration path: a host upgraded to v0.2 starts with an empty log; nothing is reconstructed
  for earlier actions (the ban list keeps its own `banned_by` and `created_at`). Existing roles
  do not have bit 17, so at first only the owner and administrators can read the log, until a
  role is granted it. Hosts of v0.1 do not have the route (`UNSUPPORTED` or `NOT_FOUND`), and
  clients hide the screen when the capabilities list (core §13.2) lacks it.
