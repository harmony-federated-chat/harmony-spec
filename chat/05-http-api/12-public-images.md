<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.12 Public images (host and provider)

Community icons, group DM icons and avatars are not encrypted.

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /images` | S (host) / Own (provider) | body `image/png`, `image/jpeg` or `image/webp`, ≤ 2 MiB → `{ "id": ULID }` |
| `GET /images/{id}` | None | → the image |

The server MUST verify the content type by magic bytes and SHOULD re-encode to WebP ≤ 1024 px.

(v0.2) The bytes served for an id MUST never change, and `GET /images/{id}.{hash}` is answered like
`GET /images/{id}`: `{id}.{hash}` is a picture reference with a hash, which the reader checks (§2.11.8).

(v0.2) When an avatar, banner, community or group DM icon, or persona picture is replaced or
cleared, and nothing current refers to the old image any more (no profile, community, DM or
current persona certificate on this server), the server keeps it for 30 days from then, the longest
life of a persona certificate that another server may hold, and then deletes it. An image that is
used again meanwhile is kept. An uploaded image that is never used is deleted in the same way. The
server cannot see what other servers refer to: an image that only they still name, for example as
the URL of a webhook's picture there, is deleted like any other unused one.
