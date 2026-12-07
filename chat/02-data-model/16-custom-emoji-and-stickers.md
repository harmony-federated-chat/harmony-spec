<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.16 Custom emoji and stickers (v0.2)

A community can have its own emoji and stickers. Members of the community use them in messages and
reactions. They are *community assets*, like the community icon (§2.2):

- The images are public (§5.12): they are not encrypted, and the host stores and serves them.
  **Everyone who can see the community, and its server, can see them.** Clients MUST say so where
  an emoji or sticker is uploaded.
- Their names and metadata are plaintext on the host (§3.4).
- Anything that is *sent* with them stays encrypted: that a message contains an emoji, or is a
  sticker, or that someone reacted with a custom emoji, is inside the ciphertext (§2.9.2) and not
  visible to the host.

#### 2.16.1 Emoji

```json
{
  "id": "01JE9B10...",
  "community_id": "01JE7R2V...",
  "name": "party_parrot",
  "animated": true,
  "mime": "image/gif",
  "size": 48213,
  "created_by": "alice@example.org",
  "created_at": 1764720000000
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | Also the id of the image: it is fetched with `GET /images/{id}` (§5.12) from the host of the community. |
| `name` | string | 2 to 32 characters from `a-z 0-9 _`; unique in the community. Written `:name:` in the interface. |
| `animated` | bool | Judged by the host from the file (a GIF or WebP with more than one frame). |
| `mime` | string | `image/png`, `image/gif` or `image/webp`, as stored. |
| `size` | number | Bytes as stored. |
| `created_by`, `created_at` | FID, ts | |

Limits (§7): at most 50 static and 50 animated emoji per community, 512 KiB per file. The host
decodes every upload, rejects what does not decode, and strips what it can: a static image is
re-encoded to WebP and fits 256 px; an animated image is kept as it is and MUST already fit 256
px.

#### 2.16.2 Stickers

A sticker has the same fields as an emoji, plus `description` (string?, at most 100 characters,
for accessibility). Its `name` follows the same rule and is unique among the community's
stickers. Limits (§7): at most 30 stickers per community, 1 MiB per file, 512 px. Clients
should shrink a larger still picture to fit before uploading it.

#### 2.16.3 Permissions

Everyone who can see the community may use its emoji and stickers (`SEND_MESSAGES` and, for
reactions, `ADD_REACTIONS` apply as for any message or reaction). The permission
`MANAGE_EXPRESSIONS` (bit 24, community scope, §2.5.1) lets a member create, rename and delete
emoji and stickers. Owners and administrators have it. It is not in the default `@everyone`
permissions.

#### 2.16.4 In messages

- **Text.** A custom emoji is written `<:name:id>` in the message `text`, as defined by the
  parser (§2.9.6.3), with `id` the emoji's id. `name` is the emoji's name when the message was
  written. The text is encrypted, so the host does not see it.
- **Showing.** A client looks `id` up among the emoji of the community the message is in. If the
  emoji exists, the client shows its image (at text size inside a line; large if the message
  consists of nothing but emoji and white space). If it does not exist (deleted, or the reader
  has no way to see the community's emoji), the client shows `:name:` as text. A client MUST NOT
  fetch an image from anywhere else than the community's host, and MUST NOT look an emoji up in
  another community: using emoji across communities is not part of v0.2.
- **Reactions.** The `reaction` body is `{ "emoji": { "custom": { "id", "name" } } }` (§2.9.2).
  The reaction tag (§4.7.4) of a custom emoji is computed over the emoji object
  `{ "custom": { "id": <id> } }` without the name, so that renaming an emoji does not split its
  reactions. Clients show a reaction whose emoji they cannot resolve as `:name:`.
- **Stickers.** A sticker is a message whose `message` body (§2.9.2) has a `sticker` field
  holding the sticker's id. It normally has an empty `text`. Clients show the sticker's image
  large, without text. If the sticker cannot be resolved (deleted, or not visible to the reader), a
  neutral placeholder is shown.

#### 2.16.5 Changes and deletion

Renaming an emoji does not touch messages that already use it: they carry the id. Deleting an
emoji or sticker deletes its image; messages and reactions that used it show `:name:` (or the
placeholder). Deleting a community deletes all of its emoji and stickers.

Every change is recorded in the audit log (§2.12) and announced to the members with the events
of §6.3.7.
