<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.2 Community

```json
{
  "id": "01JE7R2V3C9W4ZQ5M8N1B6T0XK",
  "host": "chat.example.org",
  "name": "Rust Friends",
  "description": "Talk about Rust",
  "icon": "01JE7R3A1D2E3F4G5H6J7K8M9N",
  "banner": null,
  "owner": "alice@example.org",
  "member_count": 42,
  "created_at": 1764720000000
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | |
| `host` | string | Domain name of the host (the visible domain name, core §5.2). |
| `name` | string | 1–100 characters. |
| `description` | string? | ≤ 1000 characters. |
| `icon` | ULID? | ID of a public image (§5.12). |
| `banner` | ULID? | (v0.2) ID of a public image (§5.12), shown above the channel list. Set like `icon`. |
| `owner` | FID | Exactly one owner. The owner has every permission. |
| `member_count` | number | |
| `created_at` | ts | |

Community name, description, icon and banner are visible to the host in plaintext, because invite
previews (§5.7) must render before the viewer is a member. See Q5.

When a community is created the host MUST create the `@everyone` role (id equal to the community
id), a category named "Text Channels" and a text channel named "general" inside it. The creating
client creates the MLS group for that channel's scope (§4.3.4).
