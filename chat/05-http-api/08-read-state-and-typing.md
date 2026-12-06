<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.8 Read state and typing (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /me/read-states` | S | → `{ "items": [ReadState] }` for all channels the caller can view on this host |
| `PUT /channels/{cid}/read` | S, `VIEW_CHANNEL` | `{ "message_id": ULID }` → ReadState |
| `POST /channels/{cid}/typing` | S, `SEND_MESSAGES` | → 204 |
| `GET /channels/{cid}/read-positions?limit=&after=` (v0.2) | S, `VIEW_CHANNEL` | → `{ "items": [ { "fid", "last_read_id", "read_at" } ], "next": string? }`, newest `read_at` first, `limit` ≤ 100 (default 50), `next` is an opaque cursor for `after`. Omits actors whose effective setting is off (§2.10.1), and the DM's positions entirely while it is a message request. |
| `GET /me/read-receipts` (v0.2) | S | → `{ "send": bool, "overrides": { "<dm id>": bool } }` |
| `PUT /me/read-receipts` (v0.2) | S | `{ "send": bool }` → same as `GET`. The host sends the actor's DM and focused-community peers a retraction (`read.update` with `last_read_id: null`) when it turns off, and the current positions when it turns on. |
| `PUT /dms/{cid}/read-receipts` (v0.2) | S, DM participant | `{ "send": bool? }` (`null` removes the override) → same as `GET /me/read-receipts` |
