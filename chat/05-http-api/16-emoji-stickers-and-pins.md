<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.16 Emoji, stickers and pins (host, v0.2)

#### 5.16.1 Emoji and stickers (§2.16)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /communities/{id}/emoji` | S, member | → `{ "items": [Emoji] }`, ordered by name |
| `POST /communities/{id}/emoji?name=<name>` | S, `MANAGE_EXPRESSIONS` | body: the image, `Content-Type` `image/png`, `image/gif` or `image/webp`, ≤ 256 KiB → 201 Emoji |
| `PATCH /communities/{id}/emoji/{eid}` | S, `MANAGE_EXPRESSIONS` | `{ "name" }` → Emoji |
| `DELETE /communities/{id}/emoji/{eid}` | S, `MANAGE_EXPRESSIONS` | → 204 |
| `GET /communities/{id}/stickers` | S, member | → `{ "items": [Sticker] }` |
| `POST /communities/{id}/stickers?name=<name>&description=<text>` | S, `MANAGE_EXPRESSIONS` | body as for emoji, ≤ 512 KiB → 201 Sticker |
| `PATCH /communities/{id}/stickers/{sid}` | S, `MANAGE_EXPRESSIONS` | `{ "name"?, "description"? }` → Sticker |
| `DELETE /communities/{id}/stickers/{sid}` | S, `MANAGE_EXPRESSIONS` | → 204 |

Errors: `VALIDATION_FAILED` for a bad name, a type that does not match the content (checked by magic
bytes, as §5.12), an image that does not decode or is too large in pixels, and for a name that is
in use (`details.field` is `name`); `LIMIT_REACHED` when the community has its maximum of
emoji (counted by static and animated) or stickers; `PAYLOAD_TOO_LARGE` over the size limit.
The image is served by `GET /images/{id}` with the emoji's or sticker's `id` (§5.12).

#### 5.16.2 Pins (§2.17)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /channels/{cid}/pins` | S, `VIEW_CHANNEL` | → `{ "items": [ { "pinned_by", "pinned_at", "message": Message } ] }`, newest pin first. `message` is the stored message as served by §5.9 (`latest_edit` and `reactions` included). |
| `PUT /channels/{cid}/pins/{mid}` | S, `PIN_MESSAGES` (or `MANAGE_MESSAGES`) | → 200 `{ "channel_id", "message_id", "pinned_by", "pinned_at" }` |
| `DELETE /channels/{cid}/pins/{mid}` | S, `PIN_MESSAGES` (or `MANAGE_MESSAGES`) | → 204 (also when the message was not pinned) |

`LIMIT_REACHED` when the channel has 50 pins; `NOT_FOUND` for a message that does not exist in
the channel, or is not visible to the caller.
