<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.11 Attachments (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /channels/{cid}/attachments` | S, `ATTACH_FILES` | `{ "size": number, "sha256": b64u }` (ciphertext) → `{ "id": ULID, "upload_path": "/attachments/<id>/content", "expires_at": ts }` |
| `PUT /attachments/{id}/content` | S, uploader | body `application/octet-stream`, exactly `size` bytes → 204; `VALIDATION_FAILED` if size or SHA-256 differ |
| `GET /attachments/{id}/content` | S | → bytes (`application/octet-stream`), supports `Range` |
| `GET /attachments/mine` | S | (v0.2) query `order` (`size`, the default: biggest first; or `oldest`), `limit`, `after` → `{ "used": number, "limit": number \| null, "items": [StoredUpload], "next": string? }` |
| `DELETE /attachments/{id}` | S, uploader | (v0.2) → 204. Deletes the blob; the message that references it stays (§5.11.2) |

A `size` above the host's limit (§7, named in `ready`, §6.3.1) is refused with
`PAYLOAD_TOO_LARGE`. The plaintext is encrypted in chunks of 64 KiB, each of which adds 16 bytes
(an empty file has one chunk), so a client compares the size of the ciphertext. A host SHOULD give
the upload of the content the time its largest attachment needs on a slow connection (v0.2).

Download is allowed if the attachment belongs to a message (or edit) the caller may read
(§3.4), or the caller uploaded it. Unattached uploads are deleted after 24 hours. Thumbnails
and embed images are separate attachments listed in `attachment_ids`.

#### 5.11.1 Storage quota (v0.2)

Each host limits the attachment storage of each actor that uploads to it, local or remote
(§7: 1 GiB by default; the host's administrators MAY set another limit per actor, and a limit
of 0 means none). An actor's usage is the sum of the ciphertext `size` of the attachments
it uploaded to this host that still exist, unattached uploads included until they are deleted.
Thumbnails are attachments and count. Avatars, banners, icons, persona pictures, custom emoji
and stickers do not count.

`POST /channels/{cid}/attachments` fails with 413 `QUOTA_EXCEEDED` when `used + size` would
exceed the actor's limit, with `details`: `{ "used": number, "limit": number, "needed": number }`
(bytes; `needed` is how much must be freed). Nothing is deleted automatically. Clients SHOULD
offer the user to delete some of their oldest uploads (`GET /attachments/mine?order=oldest`)
and then retry.

An attachment counts at least 4 KiB, also when it is smaller. A host MAY also limit what the
actors of one other server, its domain without port, store together (§7). When that total is full
the answer is `QUOTA_EXCEEDED` without `details`: the actor cannot free enough alone.

`StoredUpload`:

```json
{ "id": "01JE7S10...", "size": 482113, "created_at": 1765000000000,
  "channel_id": "01JE...", "community_id": "01JE...", "message_id": "01JE..." }
```

`community_id` is null in DMs; `message_id` is null for an upload not attached yet. The host
knows nothing else about the file: clients show its name, type and preview by decrypting the
referencing message (§2.9.4), and otherwise only where it is and its size.

`GET /attachments/mine` lists the caller's uploads on this host only. An actor's uploads to
other hosts (communities hosted elsewhere, DMs created there) are listed by those hosts.

#### 5.11.2 Deleting an upload (v0.2)

`DELETE /attachments/{id}` is allowed to the uploader only, and frees its storage at once. The
host deletes the blob, removes the id from the message's `attachment_ids` (and from those of its
edits), and emits `attachment.delete` (§6) to the message's viewers. The message itself stays.

An edit names in `attachment_ids` every picture it shows (§2.16.6): new uploads, and the attachments
that the message or its earlier edits already have. The host accepts those two and nothing else, and
the rules for attachments apply only to the new ones.

A client that finds an `AttachmentRef` in a message whose id is not in the message's
`attachment_ids` MUST NOT try to download it, and SHOULD show it as a deleted file in place of
the attachment (keeping the message's text). `GET /attachments/{id}/content` of a deleted upload
returns 404 `NOT_FOUND`.

#### 5.11.3 Attachments of reactions (v0.2)

A reaction may have one attachment, the picture of its emoji (§2.16.6). It is either

- an upload of the caller that belongs to no message yet, with all the rules for the attachments of a
  message: `ATTACH_FILES` and the host auto-moderation (§2.14); or
- the attachment of a reaction with the same `reaction_tag` on the same message. The caller then
  uploads nothing, and only the rules for reactions apply.

Anything else is refused with `VALIDATION_FAILED`, also if the attachment went in the meantime. The
host keeps the blob as long as one reaction that names it exists, and deletes it with the last one, or
with the message. It keeps counting for whoever uploaded it.

An attachment that belongs to a message, edit or reaction cannot be attached to another one in any
other way. The host MUST check this when it stores the envelope.

#### 5.11.4 What may be attached (v0.2)

`GET /channels/{cid}/attachment-limits[?message={mid}]` (session auth, `VIEW_CHANNEL`) says what the
caller may attach to a message in this channel now, or add to their own message `mid` by an edit:

```json
{ "allowed": true, "max_count": 3, "max_bytes": 1048576 }
```

`allowed` is `false` without `ATTACH_FILES`, in a DM request that takes no further message, for a
member the auto-moderation does not let attach files yet (§2.14), and if `max_count` is 0.
`max_count` and `max_bytes` are what is left of the auto-moderation's limits on attachments, after
those the message has; `null` means no limit. Bytes are those of the encrypted files. Members who are
exempt from the rules get `null`. The storage quota is not part of the answer.
