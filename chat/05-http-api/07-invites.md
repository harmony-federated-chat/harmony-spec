<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.7 Invites (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /communities/{id}/invites` | S, `CREATE_INVITE` | `{ "channel_id"?, "expires_in_seconds"?: number? (default 604800, null = never), "max_uses"?: number? }` → Invite |
| `GET /communities/{id}/invites` | S, `MANAGE_COMMUNITY` | → `{ "items": [Invite], "next" }` |
| `POST /me/invites` | S, Own | `{ "expires_in_seconds"?, "max_uses"? }` → Invite of kind `dm` (at most 20 active per actor) |
| `GET /me/invites` | S, Own | → `{ "items": [Invite], "next": null }`: the caller's personal invites that still work |
| `GET /invites/{code}` | None | → InvitePreview |
| `POST /invites/{code}/accept` | S | Community invite: → `{ "community": Community, "member": Member, "channel_id": ULID? }`, idempotent for existing members. Personal invite: → `{ "kind": "dm", "inviter": FID }`; the client then starts the DM with `inviter` as in §3.3, which also works across servers (the accepter may hold an FSAT). Counted once per actor. |
| `DELETE /invites/{code}` | S, inviter or `MANAGE_COMMUNITY` | → 204 (a personal invite: its creator only) |

InvitePreview:

```json
{ "code": "aB3dE5fG", "host": "chat.example.org",
  "community": { "id": "...", "name": "...", "description": null, "icon": null, "member_count": 42 },
  "inviter": { "fid": "alice@example.org", "display_name": "Alice" },
  "expires_at": 1765324800000, "kind": "community", "signup_available": true }
```

The preview of a personal invite has `"kind": "dm"`, no `community`, and shows the inviter's
name and avatar: `"inviter": { "fid", "display_name", "avatar" }`. `signup_available` says whether
a person without an account can create one on this host from the invite (§10.1). An invite that is
expired, used up or revoked answers `INVITE_INVALID`. A personal invite also answers `INVITE_INVALID`
to an actor the inviter blocked, so the block stays unseen. Accepting your own personal invite is a
`VALIDATION_FAILED`.

After accepting, the client adds the space to its list (§5.2), joins the groups it is entitled
to (§4.4.5) and requests history keys (§4.6.4).
