<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.4 Channels

Community channels, categories and DMs share one object type.

```json
{
  "id": "01JE7R5C...",
  "community_id": "01JE7R2V...",
  "host": "chat.example.org",
  "type": "text",
  "name": "general",
  "topic": "Anything goes",
  "parent_id": "01JE7R5A...",
  "position": 0,
  "overwrites": [],
  "inherit_overwrites": true,
  "group_id": "q83vEjRWeJCrze8SNFZ4kA",
  "last_message_id": "01JE7S00...",
  "recipients": null,
  "owner": null,
  "icon": null,
  "created_at": 1764720000000
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | |
| `community_id` | ULID? | `null` for DMs. |
| `host` | string | Host domain. |
| `type` | string | One of `category`, `text`, `announcement`, `forum` (v0.2), `voice`, `dm`, `group_dm`. |
| `name` | string? | 1–100 characters for community channels. Text channel names are lower-case, no whitespace (the server replaces runs of whitespace with `-`). Optional for `group_dm`, `null` for `dm`. |
| `topic` | string? | ≤ 1024 characters. Plaintext to the host (Q5). |
| `parent_id` | ULID? | The category, or `null`. Categories cannot be nested. |
| `position` | number | Sort order among siblings. |
| `overwrites` | Overwrite[] | §2.5.3. Empty for DMs. |
| `inherit_overwrites` | bool | If `true` and `parent_id` is set, the category's overwrites apply instead of `overwrites`. |
| `group_id` | b64u? | Current MLS group of the channel's scope. `null` for categories, and while the group is being created (§4.3.4). |
| `last_message_id` | ULID? | |
| `recipients` | FID[]? | `dm` and `group_dm` only: all participants, including the caller. |
| `owner` | FID? | `group_dm` only: the participant who can rename it and remove others. |
| `icon` | ULID? | `group_dm` only. |
| `slowmode_seconds` | number | (v0.2) Slow mode (§2.13): 0 (off, the default) to 21600. `text` and `announcement` channels only; absent or 0 elsewhere. Hosts that predate v0.2 omit it, and clients read a missing value as 0. |
| `personas` | object? | (v0.2) `dm` and `group_dm` only: FID → PersonaCert of the participants presenting a persona here (§2.11.5). |
| `created_at` | ts | |

Channel types:

- `category`: a container. Holds no messages and has no MLS group.
- `text`: an encrypted text channel.
- `announcement`: an encrypted text channel where only members with `POST_ANNOUNCEMENTS` post
  top-level messages (v0.2, §2.18.6). In v0.1 it behaves exactly like `text`. Following
  announcements into other communities is deferred (§10).
- `forum`: (v0.2, §2.18.5) a channel whose top-level items are threads (posts). It holds no
  top-level messages and has an MLS group like a `text` channel.
- `voice`: a voice channel, defined by the [harmony-voice](../../harmony-voice.md) extension
  (harmony-voice §2.1). It belongs to a scope and has an MLS group like a `text` channel (§4.3.2)
  but holds no messages (sending answers `UNSUPPORTED`). Servers that do not implement
  harmony-voice MUST reject creating one with `UNSUPPORTED`. Clients without voice support MUST
  display channels of type `voice`, and of any unknown type, as non-interactive entries and MUST
  NOT fail on them.
- `dm`: exactly two participants. Hosted on the provider of the participant who created it.
- `group_dm`: 2–10 participants. Hosted on the creator's provider.
