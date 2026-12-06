<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.3 Roles

```json
{
  "id": "01JE7R4B...",
  "community_id": "01JE7R2V...",
  "name": "Moderators",
  "color": 3447003,
  "position": 1,
  "permissions": "8396",
  "hoist": true,
  "mentionable": true
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | For `@everyone`: equal to `community_id`. |
| `name` | string | 1–100 characters. `@everyone` cannot be renamed. |
| `color` | number? | 24-bit RGB, `null` for no color. |
| `position` | number | 0 is `@everyone` (fixed). Higher is more powerful. Unique per community. |
| `permissions` | uint64s | Permission bitset (§2.5). |
| `hoist` | bool | Show members with this role separately in the member list. |
| `mentionable` | bool | Whether anyone with `SEND_MESSAGES` may mention the role. |

Role hierarchy: an actor may create, edit, delete, assign or remove only roles whose `position`
is below the actor's highest role, and may grant only permissions the actor holds. The owner is
exempt. Members can only be kicked, banned or have nicknames changed by actors whose highest
role is above the target's highest role (owner exempt; the owner cannot be targeted).
