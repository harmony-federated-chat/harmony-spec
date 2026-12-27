<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.16 Custom emoji and stickers (v0.2)

A community can have its own emoji and stickers. Members of the community use them in messages and
reactions, its emoji also outside the community (§2.16.6). They are *community assets*, like the community icon (§2.2):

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
  consists of nothing but emoji and white space). If it does not exist there, the client shows the
  picture that came with the message (§2.16.6). If there is none either, or it cannot be shown,
  the client shows `:name:` as text. A client MUST NOT fetch an image from anywhere else than the
  host of the conversation, and MUST NOT look an emoji it reads up in another community: that
  would tell that community's host who reads what.
- **Reactions.** The `reaction` body is `{ "emoji": { "custom": { "id", "name" } } }` (§2.9.2),
  with a `picture` for an emoji from outside (§2.16.6). The reaction tag (§4.7.4) is computed
  without the name, so that renaming an emoji does not split its reactions. Clients show a
  reaction whose emoji they cannot resolve as `:name:`.
- **Stickers.** A sticker is a message whose `message` body (§2.9.2) has a `sticker` field
  holding the sticker's id. It normally has an empty `text`. Clients show the sticker's image
  large, without text. If the sticker cannot be resolved (deleted, or not visible to the reader), a
  neutral placeholder is shown.

#### 2.16.5 Changes and deletion

Renaming an emoji does not touch messages that already use it: they carry the id. Deleting an
emoji or sticker deletes its image; messages and reactions that used it in the community show
`:name:` (or the placeholder). Pictures that were sent with a message (§2.16.6) stay with it. Deleting a community deletes all of its emoji and stickers.

Every change is recorded in the audit log (§2.12) and announced to the members with the events
of §6.3.7.

#### 2.16.6 Outside the community

A member of a community can use its emoji in every conversation they can write in: in direct and
group messages, in other communities and on other servers. The picture then travels with the
message, so every reader of the message sees it, also one who is not in the emoji's community, and
also after the emoji was deleted or its community is gone.

**The picture.** It is an attachment (§2.9.4, §5.11) on the host of the conversation, encrypted like
any other (§4.7.3), and described inside the ciphertext by a `Picture`:

```json
{
  "id": "01JE7S10...",
  "size": 9134,
  "animated": false,
  "digest": "<b64u of SHA-256 over the picture>",
  "key": "<32 bytes b64u>",
  "nonce_prefix": "<15 bytes b64u>",
  "chunk_size": 65536,
  "sha256": "<b64u of SHA-256 over the stored ciphertext blob>"
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | The attachment. Every envelope that shows it lists it in `attachment_ids` (§5.11.2). |
| `size` | number | Bytes of the picture, at most 512 KiB. The encrypted file is longer: the picture is followed by zero bytes up to 16, 32, 64, 128, 256 or 512 KiB, the smallest that holds it. The images of emoji are public, and their exact size would tell the host which one it is. |
| `animated` | bool | A hint for how to show it. |
| `digest` | b64u | Names the picture itself, wherever and by whom it was uploaded. |
| the others | | As in an `AttachmentRef` (§2.9.4). |

**In a message or edit**, the body has a list `expressions`, with one entry per emoji from outside:

```json
"expressions": [ { "kind": "emoji", "id": "01JE9B10...", "name": "party_parrot", "picture": { } } ]
```

The text form stays `<:name:id>`; an entry belongs to every `<:…:id>` in the text with its `id`. A
message has at most 10 entries, each `id` once. Readers skip a `kind` they do not know (stickers may
come the same way later), later entries with the same `id`, what is beyond the limit, and an entry
whose `name` or `id` is not one an emoji can have (§2.16.1) or whose picture is not in the
envelope's `attachment_ids`.

**In a reaction**, the emoji object has the picture:
`{ "emoji": { "custom": { "id", "name", "picture": { } } } }`. Readers do not read a reaction whose
`name` or `id` is not one an emoji can have, or whose picture is not in its `attachment_ids`.

**Sending.**

- Emoji of the community the conversation belongs to are sent without a picture, as before.
- Each message gets a blob of its own, with a fresh key, also if the same emoji was sent before. An
  attachment belongs to one message and is deleted with it, and a blob that is named twice would tell
  the host that both messages have the same emoji. An edit uses the pictures its message already has:
  it repeats their entries, for the emoji still in the text, and names them in its `attachment_ids`
  with its new uploads (§5.11.2).
- Whoever joins a reaction with a picture uses the same `picture`, unchanged, and names its `id` in
  `attachment_ids` (§5.11.3). They need not be a member of the emoji's community. Before that,
  clients MUST open the file: anybody can put a file that does not open into a reaction. They try the
  other samples of the reaction (§2.9.1), and whoever has the emoji uploads the picture anew.
- The sender gets the image from the emoji's community as its members do. Clients SHOULD have
  fetched it before, when they offer it for choosing, and not at the moment of sending (§4.13).
- Sending a picture is sending an attachment: it needs `ATTACH_FILES`, is subject to the host's
  rules for attachments (§2.14) and counts towards the storage quota (§5.11.1). Clients MUST ask the
  host what may be attached (§5.11.4) before they upload a picture, and MUST NOT send one that would
  be refused: the auto-moderation would time the member out for using an emoji. If the picture cannot
  be sent, clients SHOULD send the text without it, and tell the user.

**Reading.** The picture comes from another member and is not to be trusted. Clients MUST

- fetch it only from the host of the conversation, and give up if the blob is longer than one of the
  sizes above, encrypted;
- check `sha256` and `digest`, and that the bytes are a PNG, GIF or WebP file of at most 256 × 256
  px, by the bytes and not by anything the sender says. Anything else, SVG included, is not shown;
- before anything decodes it, go through all of its blocks or chunks, and refuse it if it is cut off,
  if a frame (a GIF image descriptor, an APNG `fcTL`, a WebP `ANMF`, or the bitstream inside one) is
  not wholly within the picture's size, or if it has more than 512 frames (so at most 2^25 pixels
  in all). The size in the head of a file alone says nothing: browsers make room for a frame that is
  bigger. Refused too is what readers do not all read as long as it says: a GIF graphic control block
  whose length is not 4, a block of a `NETSCAPE2.0` or `ANIMEXTS1.0` extension shorter than 3 bytes,
  a PNG `acTL` or `fcTL` and a WebP `VP8X` that are not of their fixed sizes. Hosts apply the same to
  animated emoji and stickers when they are uploaded;
- show it only in the message or reaction it came with. It MUST NOT take the place of an emoji of the
  conversation's community with the same `id`, and is never offered for choosing.

A client may keep pictures it has checked by their `digest`, and needs not fetch the same one twice.
Clients that do not know pictures show `:name:`.

**Older versions.** Servers are updated before clients. A host that does not know §5.11.3 and §5.11.4
would let a reaction's picture be taken away from those who share it; a client therefore sends no
picture to a host that does not answer §5.11.4. A client from before pictures, on an updated host,
shows `:name:`, and its click on such a reaction makes a second one without a picture.
