<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.5 Channels and roles (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /communities/{id}/channels` | S, `MANAGE_CHANNELS` | `{ "type", "name", "topic"?, "parent_id"?, "overwrites"?, "inherit_overwrites"?, "slowmode_seconds"? }` → Channel |
| `PATCH /channels/{cid}` | S, `MANAGE_CHANNELS` (overwrites, and a move that changes them, also `MANAGE_ROLES`) | any of `name`, `topic`, `parent_id`, `overwrites`, `inherit_overwrites`, (v0.2) `slowmode_seconds` (0–21600, §2.13) → Channel |
| `DELETE /channels/{cid}` | S, `MANAGE_CHANNELS` | → 204. Deleting a category moves its children to `parent_id: null`. In the same transaction, every child with `inherit_overwrites: true` receives a copy of the category's overwrites and gets `inherit_overwrites: false`, so deleting a private category never makes its channels visible to anyone who could not see them; children that do not inherit keep their own list. |
| `PUT /communities/{id}/channels/positions` | S, `MANAGE_CHANNELS` | `[ { "id", "position", "parent_id"? } ]` → `{ "items": [Channel] }`. Every listed channel must be visible to the caller; one that is not is answered like an unknown one. A channel whose `position` or `parent_id` the request changes needs `MANAGE_CHANNELS` in it, and `MANAGE_ROLES` if the move changes its effective overwrites (§2.5.3). |
| `GET /communities/{id}/roles` | S, member | → `{ "items": [Role] }` |
| `POST /communities/{id}/roles` | S, `MANAGE_ROLES` | `{ "name", "permissions"?, "color"?, "hoist"?, "mentionable"? }` → Role (position 1, others shift up) |
| `PATCH /roles/{rid}` | S, `MANAGE_ROLES` + hierarchy | any Role field except `id`, `position` → Role |
| `DELETE /roles/{rid}` | S, `MANAGE_ROLES` + hierarchy | → 204. `@everyone` cannot be deleted. |
| `PUT /communities/{id}/roles/positions` | S, `MANAGE_ROLES` + hierarchy | `[ { "id", "position" } ]` → `{ "items": [Role] }` |

**Moving channels (`PATCH` and positions).** A move to another category changes who sees a channel
that inherits, so it needs `MANAGE_ROLES` in the channel whenever the effective overwrite list
(§2.5.3) before and after differ. A category named as the new parent must be visible to the caller;
one that is not is answered like one that does not exist.

Channel and overwrite changes may change scopes (§4.3.6); the host performs scope bookkeeping
in the same transaction and then emits events.
