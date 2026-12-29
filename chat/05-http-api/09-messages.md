<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.9 Messages (host)

#### 5.9.1 Reading

`GET /channels/{cid}/messages` (S, `VIEW_CHANNEL`, history rule §3.4)

Query: exactly one of `before`, `after`, `around` (message id; none = latest), and `limit`
(1–100, default 50). Response:

```json
{ "items": [ /* Envelope + latest_edit + reactions, ascending by id */ ],
  "has_more_before": true, "has_more_after": false }
```

`GET /channels/{cid}/messages/{mid}` → one envelope with `latest_edit` and `reactions`.

`GET /channels/{cid}/messages/{mid}/edits` → `{ "items": [Envelope], "next": string? }` the kept
revisions, ascending, in pages: query `limit` (1 to 100, default 100) and `after` (the `next`
of the page before). A server keeps at most 100 edits of a message (§7), always the first and
the latest; what a dropped edit attached stays with the message.

`GET /channels/{cid}/messages/{mid}/reactions/{tag}` → `{ "items": [ { "fid": FID } ], "next" }`
(cursor `after` = FID).

#### 5.9.2 Sending

`POST /channels/{cid}/messages` (S, `SEND_MESSAGES`; `ATTACH_FILES` if `attachment_ids` is not
empty)

Request: the envelope without `id`, `created_at` (§2.9.1), with `kind: "message"`. The host:

1. Checks permissions, `client_ts` skew, sizes and limits.
2. Checks `group_id` equals the channel's current group (else `STALE_EPOCH` with the current
   group in `details.group_id`) and `epoch` equals its current epoch, and the device is in
   `R(g)` (else `NOT_ENTITLED`).
3. Verifies the outer signature (§4.8.1).
4. Checks every `attachment_ids` entry is an upload by the same actor for this channel, not yet
   attached.
4a. (v0.2) For `kind: "message"` in a community channel, and only for a new envelope (not a
   retry): refuses a timed-out member (`MEMBER_TIMED_OUT`, §2.14; also for edits and
   reactions), applies the channel's slow mode (`SLOWMODE`, §2.13) and the host auto-moderation
   rules (`AUTOMOD_BLOCKED`, §2.15a), in that order.
5. Stores `mention_hints` unchanged (they are signed), but ignores `everyone` and
   non-mentionable roles in them when counting mentions (§2.10) if the author lacks
   `MENTION_EVERYONE`.
6. Stores, assigns `id` and `created_at`, emits `message.create`, responds `201` with the
   envelope.

A repeated `client_ref` returns `200` with the stored envelope.

#### 5.9.3 Editing

`POST /channels/{cid}/messages/{mid}/edits` (S, author of `mid`, `SEND_MESSAGES`): envelope with
`kind: "edit"`, `target_id: mid`. Same checks as sending. Emits `message.update`. → `201`.

For a message in a thread the permissions are those of sending to the thread instead
(`SEND_MESSAGES_IN_THREADS`, and `MANAGE_THREADS` if it is locked, §2.18.2). An edit that adds
attachments is subject to the host rules on attachments (§2.15a), counted with those the message
already has. In a DM whose other participants are all pending, an edit counts as a further message
and is refused (`DM_REQUEST_PENDING`). Slow mode and the other host rules do not apply to edits.

#### 5.9.4 Reactions

| Method, path | Auth | Request → Response |
|---|---|---|
| `PUT /channels/{cid}/messages/{mid}/reactions` | S, `VIEW_CHANNEL`; `ADD_REACTIONS` if the tag is new on this message | envelope with `kind: "reaction"`, `target_id: mid`, `reaction_tag`, at most one `attachment_ids` entry (§5.11.3) → `201` envelope (or `200` if the caller already reacted with this tag) |
| `DELETE /channels/{cid}/messages/{mid}/reactions/{tag}/@me` | S | → 204 |
| `DELETE /channels/{cid}/messages/{mid}/reactions/{tag}/{fid}` | S, `MANAGE_MESSAGES` | → 204 |

#### 5.9.5 Deleting

`DELETE /channels/{cid}/messages/{mid}` (S, author or `MANAGE_MESSAGES`; `?reason=` (v0.2) for the audit log) → 204. Removes the
message, its edits, reactions and attachments (§2.9.3). Emits `message.delete`.

#### 5.9.6 Key epochs

`GET /channels/{cid}/key-epochs` (S, `VIEW_CHANNEL`)

Query: `after` (cursor), `limit` (1–1000, default 1000). Response:

```json
{ "items": [ { "group_id": "<b64u>", "epoch": 12, "first_message_id": "01JE...",
               "last_message_id": "01JE...", "count": 57 } ],
  "next": null }
```

Lists every `(group, epoch)` pair that has stored envelopes in the channel, newest first,
restricted by the history rule (§3.4).

#### 5.9.7 Reports

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /reports` | S, `VIEW_CHANNEL` on the channel | ReportRequest → Report |
| `GET /communities/{id}/reports` | S, `MODERATE_REPORTS` | `?status=open` → `{ "items": [Report], "next" }` |
| `POST /server-reports` | S, actors of the host only | (v0.2, optional) `{ "domain", "reason", "comment"?: string }` → `201`. Reports a whole server to the administrators of the reporter's own server. A second report of the same domain replaces the open one. |
| `PATCH /reports/{rid}` | S, `MODERATE_REPORTS` | `{ "status": "resolved" \| "dismissed", "note"?: string }` → Report. (v0.2) Recorded in the audit log (`report.update`). |

ReportRequest:

```json
{
  "reason": "harassment",
  "comment": "optional text, ≤ 1000 characters",
  "evidence": [ {
    "envelope": { /* the stored envelope, unchanged */ },
    "plaintext": "<b64u of the decrypted plaintext bytes without padding>",
    "cert": "<PEM of the author's ID-Cert named by cert_serial>"
  } ]
}
```

`reason` is one of `spam`, `harassment`, `illegal`, `self_harm`, `other`. (v0.2) A request may
carry `"automod_rule": string?`, the name of the content rule (§2.15b) whose match the client
reports; the host keeps one open report per reported message with `automod_rule` set and answers
a further one with `200` and the existing report. `evidence[0]` is the
reported message; up to 5 more are context (§4.11). Report adds `id`, `community_id` (or
`null`), `channel_id`, `reporter`, `status`, `created_at`. Validation per §4.11.
