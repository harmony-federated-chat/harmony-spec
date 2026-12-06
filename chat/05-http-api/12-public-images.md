<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.12 Public images (host and provider)

Community icons, group DM icons and avatars are not encrypted.

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /images` | S (host) / Own (provider) | body `image/png`, `image/jpeg` or `image/webp`, ≤ 2 MiB → `{ "id": ULID }` |
| `GET /images/{id}` | None | → the image |

The server MUST verify the content type by magic bytes and SHOULD re-encode to WebP ≤ 1024 px.
