<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.17 Threads and forums (host, v0.2)

Thread objects are described in §2.18.1. All routes are authenticated by session (S) and refuse
DMs with `VALIDATION_FAILED`.

#### 5.17.1 Threads

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /channels/{cid}/threads?archived=<bool>&limit=<n>&before=<ts>` | S, `VIEW_CHANNEL` | → `{ "items": [Thread] }`, newest `last_activity_at` first. `archived` unset: all; `true` or `false` filters by the effective state. `limit` 1–100, default 50; `before` pages by `last_activity_at`. |
| `POST /channels/{cid}/threads` | S, `CREATE_THREADS` | From a message: `{ "name", "message_id", "auto_archive_minutes"? }`. Forum post: the first message's envelope (§2.9.1, `kind: "message"`, checked like §5.9.2) plus `name` and `auto_archive_minutes`?. → 201 `{ "thread": Thread, "message": Envelope? }` (`message` for forum posts only). |
| `GET /threads/{tid}` | S, `VIEW_CHANNEL` | → Thread |
| `PATCH /threads/{tid}` | S, owner or `MANAGE_THREADS` (`locked` needs `MANAGE_THREADS`) | `{ "name"?, "archived"?, "locked"?, "auto_archive_minutes"? }` → Thread |
| `DELETE /threads/{tid}` | S, owner or `MANAGE_THREADS` | → 204 |

Errors: `VALIDATION_FAILED` for a bad name or `auto_archive_minutes`, a `message_id` that is
in a thread already, a forum post without an envelope, or a thread request in a `voice`,
`category` or DM channel; `ALREADY_EXISTS` if the message has a thread; `NOT_FOUND` for an
unknown or invisible channel, thread or message; `LIMIT_REACHED` at 1000 unarchived threads;
`MISSING_PERMISSION` also for a locked thread without `MANAGE_THREADS`.

#### 5.17.2 Messages of a thread

- `POST /channels/{cid}/messages?thread_id=<tid>` (§5.9.2; the thread is a query parameter, not part of the signed envelope): needs
  `SEND_MESSAGES_IN_THREADS` instead of `SEND_MESSAGES`. `NOT_FOUND` if the thread is not in the
  channel. In a `forum` channel `thread_id` is required, and a first message is sent with `POST /channels/{cid}/threads` instead; in an `announcement` channel a message
  without `thread_id` needs `POST_ANNOUNCEMENTS` too.
- `GET /channels/{cid}/messages?thread_id=<tid>` (§5.9.1): the messages of that thread, with
  the usual paging. Without `thread_id`, only messages that are not in a thread are listed.
- `GET /channels/{cid}/messages/{mid}` and the edit, reaction and delete routes need no
  `thread_id`.

#### 5.17.3 Thread read state

| Method, path | Auth | Request → Response |
|---|---|---|
| `PUT /threads/{tid}/read` | S, `VIEW_CHANNEL` | `{ "message_id": ULID }` → `{ "thread_id", "channel_id", "last_read_id", "mention_count" }`; the position only moves forward |
