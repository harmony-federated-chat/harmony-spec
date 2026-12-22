<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.19 Integrations (host, v0.2)

The data is described in §2.20. Auth: S is a session token; T is the webhook token in the URL.

#### 5.19.1 Webhooks

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /communities/{id}/webhooks` | S | → `{ "items": Webhook[] }`. Needs `MANAGE_WEBHOOKS`; only webhooks of channels the caller can view. |
| `POST /communities/{id}/webhooks` | S | `{ "channel_id", "name", "avatar_url"? }` → 201 `Webhook` plus `token` and `url`. Needs `MANAGE_WEBHOOKS` and `VIEW_CHANNEL` on the channel. The token is shown only here. |
| `PATCH /communities/{id}/webhooks/{wid}` | S | `{ "name"?, "avatar_url"? (null clears) }` → `Webhook`. Needs `MANAGE_WEBHOOKS`. |
| `DELETE /communities/{id}/webhooks/{wid}` | S | → 204. Needs `MANAGE_WEBHOOKS`. The token stops working at once. |
| `POST /webhooks/{wid}/{token}` | T | `{ "content", "username"?, "avatar_url"? }` → 201 webhook message (§2.20.2). No session is needed or accepted. |

Errors: `VALIDATION_FAILED` for a bad name, content, `username` (1 to 80 characters) or URL, or
a channel that is not a text channel of the community or that the caller cannot view; `LIMIT_REACHED` for too many webhooks;
`MISSING_PERMISSION` without `MANAGE_WEBHOOKS`; `NOT_FOUND` for an unknown webhook or a wrong
token (the same answer for both); `RATE_LIMITED` (with `retry_after`) over the rate limit of
§7; `PAYLOAD_TOO_LARGE` over 16 KiB of body.

Audit log (§2.12): `webhook.create` and `webhook.delete` (target type `webhook`, `channel_id`
set, `changes` `{ "name" }`).

The host publishes the new message as `message.create` (§6.3) to the channel's viewers, like
any message, including members from other servers (§3.3).

#### 5.19.2 Commands

| Method, path | Auth | Request → Response |
|---|---|---|
| `PUT /communities/{id}/commands` | S (a bot) | `{ "commands": Command[] }` → `{ "commands": Command[] }`. Replaces the caller's commands in the community. The caller must be a bot and a member. |
| `GET /communities/{id}/commands` | S | → `{ "items": [ { "bot": FID, "commands": Command[] } ] }`: bots that are members of the community and have commands. Any member may list. |

Errors: `VALIDATION_FAILED` for a bad command or option, a duplicate name or too many commands
or options; `MISSING_PERMISSION` if the caller is not a bot; `NOT_FOUND` if the caller is not a
member of the community. Invoking a command has no route: it is an ordinary message (§2.20.4).
