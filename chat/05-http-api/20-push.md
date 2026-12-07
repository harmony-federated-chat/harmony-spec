<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.20 Push notifications (host, v0.2)

The data is described in §2.21. Routes are authenticated by session (S) and act on the caller
only.

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /push/vapid-key` | S | → `{ "public_key": "<base64url, 65 bytes>" }` (the host's VAPID key, §2.21.2) |
| `PUT /me/push-subscription` | S | `{ "endpoint", "keys": { "p256dh", "auth" } }` → `PushSubscription`. Registers or replaces the subscription of the calling device (`201` when new, `200` when replaced). |
| `GET /me/push-subscriptions` | S | → `{ "items": [PushSubscription] }`, every device of the actor |
| `DELETE /me/push-subscriptions/{id}` | S | → `204`. `404` when it is not the caller's. |
| `GET /me/notification-settings` | S | → `{ "communities": [{ "community_id", "level", "muted_until" }], "channels": [{ "channel_id", "community_id"?, "level", "muted_until" }] }` (only scopes with a setting) |
| `PUT /communities/{id}/notification-settings` | S, member | `{ "level"?, "muted_until"? }` → `NotificationSetting`. An absent field stays as it is; `null` clears it. A setting with both null is deleted. |
| `PUT /channels/{cid}/notification-settings` | S, can view the channel | the same, for a channel or DM |

`PushSubscription` is as in §2.21.1 (the `keys` are not returned, only `id`, `session_id`,
`endpoint` and `created_at`). Errors: `VALIDATION_FAILED` for an endpoint that is not an allowed
`https` URL, keys of the wrong length or not a valid P-256 point, an unknown `level`, or a
`muted_until` that is not a timestamp; `NOT_FOUND` for an unknown community or channel;
`MISSING_PERMISSION` is not used (the settings are the member's own). The change is announced
as `notification_settings.update` (§6.3).
