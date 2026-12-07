<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.18 Custom status and activity (host, v0.2)

The data is described in §2.19. Routes are authenticated by session (S) and act on the caller
only.

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /me/status` | S | → `Status` (`{}` if none; an expired custom status is not returned) |
| `PUT /me/status` | S | `{ "custom"?: Custom \| null, "activity"?: Activity \| null }` → `Status`. A field that is absent stays as it is; `null` clears it; an object replaces it. |

`Custom` is `{ "emoji"?, "text"?, "expires_at"? }` and `Activity` is `{ "kind", "text" }`, as in
§2.19.2. Errors: `VALIDATION_FAILED` for a custom status with neither emoji nor text, text of
the wrong length, an unknown activity `kind`, an `expires_at` that is past or more than 7 days
away, an emoji that is too long, or a custom emoji that does not exist or whose community the
caller has not joined. The change takes effect at once for the caller's presence; see §2.19.3
for the events. The `ready` `presences` (§6.3.1) carry the status fields.
