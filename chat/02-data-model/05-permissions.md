<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.5 Permissions

#### 2.5.1 Permission bits

Permissions are a 64-bit bitset, encoded as `uint64s`. Bit `n` has value `2^n`.

| Bit | Name | Scope | Meaning |
|---|---|---|---|
| 0 | `VIEW_CHANNEL` | channel | See the channel; be a member of its MLS group. |
| 1 | `SEND_MESSAGES` | channel | Post messages. |
| 2 | `READ_MESSAGE_HISTORY` | channel | Read messages sent before the member joined the community, and receive history keys for them (§4.6). |
| 3 | `ADD_REACTIONS` | channel | Add new reaction emoji (reacting with an existing one only needs `VIEW_CHANNEL`). |
| 4 | `ATTACH_FILES` | channel | Upload attachments. |
| 5 | `EMBED_LINKS` | channel | Link previews in the member's messages are shown. |
| 6 | `MENTION_EVERYONE` | channel | `everyone` mentions and mentions of non-mentionable roles notify. |
| 7 | `MANAGE_MESSAGES` | channel | Delete other members' messages, remove others' reactions. Also bypasses slow mode (§2.13). |
| 8 | `MANAGE_CHANNELS` | channel | Create, edit, delete and reorder channels and categories. |
| 9 | `MANAGE_ROLES` | channel | Manage roles (community) and overwrites (channel). |
| 10 | `CREATE_INVITE` | channel | Create invites. |
| 11 | `MANAGE_COMMUNITY` | community | Edit name, description and icon; manage and revoke all invites. |
| 12 | `KICK_MEMBERS` | community | Kick members; (v0.2) time members out (§2.14). |
| 13 | `BAN_MEMBERS` | community | |
| 14 | `CHANGE_NICKNAME` | community | Change one's own nickname. |
| 15 | `MANAGE_NICKNAMES` | community | Change other members' nicknames. |
| 16 | `MODERATE_REPORTS` | community | Receive and resolve reports (§4.11). |
| 17 | `VIEW_AUDIT_LOG` | community | (v0.2) Read the audit log (§2.12) and receive `audit.create`. |
| 18 | `CONNECT` | channel | Join a voice channel (harmony-voice §2.5). |
| 19 | `SPEAK` | channel | Be audible in a voice channel (harmony-voice §2.5). |
| 20 | `VIDEO` | channel | Send camera and screen share in a voice channel (harmony-voice §2.5). |
| 21 | `MUTE_MEMBERS` | channel | Server-mute others in voice (harmony-voice §2.5). |
| 22 | `DEAFEN_MEMBERS` | channel | Server-deafen others in voice (harmony-voice §2.5). |
| 23 | `MOVE_MEMBERS` | channel | Move others between voice channels, or disconnect them (harmony-voice §2.5). |
| 24 | `MANAGE_EXPRESSIONS` | community | (v0.2) Create, rename and delete custom emoji and stickers (§2.16). |
| 25 | `PIN_MESSAGES` | channel | (v0.2) Pin and unpin messages (§2.17). Members with `MANAGE_MESSAGES` can too. |
| 26 | `CREATE_THREADS` | channel | (v0.2) Start a thread from a message, or a post in a forum channel (§2.18). |
| 27 | `SEND_MESSAGES_IN_THREADS` | channel | (v0.2) Send messages in threads (§2.18.2). |
| 28 | `MANAGE_THREADS` | channel | (v0.2) Rename, archive, lock and delete any thread (§2.18.4). |
| 29 | `POST_ANNOUNCEMENTS` | channel | (v0.2) Post top-level messages in an `announcement` channel (§2.18.6). |
| 30 | `MANAGE_WEBHOOKS` | community | (v0.2) Create, rename and delete webhooks (§2.20.1). |
| 31 | `ADMINISTRATOR` | community | All permissions in all channels; bypasses overwrites. |
| 32–63 | | | Reserved. Servers MUST reject bitsets with reserved bits set. |

Default `@everyone` permissions for a new community:
`VIEW_CHANNEL | SEND_MESSAGES | READ_MESSAGE_HISTORY | ADD_REACTIONS | ATTACH_FILES | EMBED_LINKS | CREATE_INVITE | CHANGE_NICKNAME`
= `"17471"` in v0.1. From v0.2 it also has `CREATE_THREADS | SEND_MESSAGES_IN_THREADS`
= `"201344063"`. A v0.2 host adds these two bits to the `@everyone` role of existing communities
when it first starts with threads, so that threads work there; admins can remove them again.
A host that implements harmony-voice also gives `@everyone` `CONNECT | SPEAK | VIDEO` (bits
18–20), for new communities and, once, for existing ones (harmony-voice §2.1).

In DMs and group DMs every participant has bits 0–7, 10 and 25; the `group_dm` owner can also
rename it and remove participants. No other permissions apply to DMs.

#### 2.5.2 Base permissions

The base permissions of a member are the bitwise OR of the `permissions` of `@everyone` and of
every role the member has. If the member is the owner, or the base has `ADMINISTRATOR`, the
member has all permissions everywhere and overwrites are skipped.

#### 2.5.3 Overwrites

```json
{ "type": "role", "id": "01JE7R4B...", "allow": "1", "deny": "2" }
```

| Field | Type | Notes |
|---|---|---|
| `type` | string | `role` or `member`. |
| `id` | ULID or FID | Role id, or member FID. |
| `allow` | uint64s | Only channel-scope bits. |
| `deny` | uint64s | Only channel-scope bits. `allow & deny` MUST be 0. |

The effective overwrite list of a channel is the parent category's `overwrites` if
`inherit_overwrites` is `true` and `parent_id` is set, otherwise the channel's own `overwrites`. A
channel that inherits from a category that does not exist is hidden from everyone but the owner and
administrators.

A change of the overwrites in force (also by creating a channel with overwrites, syncing it or
moving it) changes a bit of a role or member if the bit is newly allowed or denied, or no longer
is, including when an overwrite is removed. For each changed bit the caller MUST hold it in the
channel. If the change newly denies a bit of a role or member, or no longer allows one, the role or
member MUST also be below the caller (§2.3); a caller's own member overwrite is exempt from this.
Newly allowing a bit, and no longer denying one, takes nothing from anybody and needs no rank. The
owner is exempt from both. The host refuses with `ROLE_HIERARCHY`.

A channel or category has at most 100 overwrites. A longer list is refused unless it is no longer
than the one it replaces.

#### 2.5.4 Resolution

Given base permissions `P` and the effective overwrite list of a channel:

1. If the member has all permissions (§2.5.2), stop.
2. Apply the `@everyone` role overwrite: `P = (P & ~deny) | allow`.
3. Collect all role overwrites for roles the member has: `A` = OR of their `allow`, `D` = OR of
   their `deny`. `P = (P & ~D) | A`.
4. Apply the member overwrite for the member's FID, if any: `P = (P & ~deny) | allow`.
5. If `VIEW_CHANNEL` is not in `P`, the member has no channel-scope permissions in the channel.
6. If `SEND_MESSAGES` is not in `P`, `MENTION_EVERYONE`, `ATTACH_FILES` and `EMBED_LINKS` are
   also cleared.

Community-scope bits are taken from the base permissions only.
