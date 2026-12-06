<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.11 Attachments (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /channels/{cid}/attachments` | S, `ATTACH_FILES` | `{ "size": number, "sha256": b64u }` (ciphertext) → `{ "id": ULID, "upload_path": "/attachments/<id>/content", "expires_at": ts }` |
| `PUT /attachments/{id}/content` | S, uploader | body `application/octet-stream`, exactly `size` bytes → 204; `VALIDATION_FAILED` if size or SHA-256 differ |
| `GET /attachments/{id}/content` | S | → bytes (`application/octet-stream`), supports `Range` |

Download is allowed if the attachment belongs to a message (or edit) the caller may read
(§3.4), or the caller uploaded it. Unattached uploads are deleted after 24 hours. Thumbnails
and embed images are separate attachments listed in `attachment_ids`.
