<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.18 Threads, forums and announcements (v0.2)

A *thread* is a named side conversation inside a community channel. A *forum* channel holds
threads as its top-level items. An *announcement* channel restricts who posts.

#### 2.18.1 Thread

```json
{
  "id": "01JE8A00...",
  "channel_id": "01JE7R5C...",
  "community_id": "01JE7R2V...",
  "host": "chat.example.org",
  "name": "Release planning",
  "owner": "alice@example.org",
  "origin_message_id": "01JE7S00...",
  "first_message_id": null,
  "archived": false,
  "locked": false,
  "auto_archive_minutes": 1440,
  "last_activity_at": 1764720100000,
  "last_message_id": "01JE8A10...",
  "message_count": 12,
  "created_at": 1764720000000,
  "last_read_id": "01JE8A05...",
  "mention_count": 1
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | |
| `channel_id` | ULID | The parent channel: `text`, `announcement` or `forum`. Threads exist in community channels only, not in DMs. |
| `name` | string | 1–100 characters. Plaintext to the host, like channel names (§3.4). For a forum post this is the post's title. |
| `owner` | FID | Who started it. |
| `origin_message_id` | ULID? | The channel message the thread started from. `null` for forum posts, and after that message was deleted. |
| `first_message_id` | ULID? | Forum posts only: the post's first message, sent together with the thread. |
| `archived` | bool | Effective state: set by a member, or derived from inactivity (§2.18.4). |
| `locked` | bool | Only members with `MANAGE_THREADS` can send to, rename or unarchive a locked thread. |
| `auto_archive_minutes` | number | Inactivity after which the thread counts as archived: 60, 1440, 4320 or 10080. Default 1440. |
| `last_activity_at` | ts | Creation, or the last message sent to the thread. |
| `last_message_id` | ULID? | |
| `message_count` | number | Messages in the thread (`kind: "message"`), as known to the host. |
| `created_at` | ts | |
| `last_read_id`, `mention_count` | ULID?, number | Only when served to a member over HTTP (§5.17): that member's read state (§2.18.7). Absent from gateway events. |

#### 2.18.2 Messages in a thread

A thread is a field of the message, not a child channel: a thread message is an ordinary
envelope of the parent channel (§2.9.1) that the host stores and serves with a `thread_id`.

**Why not a child channel.** A channel owns an MLS group scope, permission overwrites, a
position in the channel list, read state and history keys (§2.4, §4.3). A child channel would
need all of those again and would have to follow every change of the parent's overwrites, or
diverge from them. With a message field, threads reuse the parent's MLS group, history keys,
membership, permissions, pins, moderation, reports and attachments without change, and
cost one nullable column and one table.

Consequences:

- **No private threads.** The thread shares the parent channel's MLS group (§4.3), so everyone
  who can view the channel can read the thread. Thread messages stay end-to-end encrypted in
  that group like any message; the host sees the thread's name and structure (§3.4) but not
  content.
- Channel timelines (§5.9.1) list only messages without `thread_id`. A thread's messages are
  listed with `?thread_id=` (§5.17.2).
- Edits, reactions and deletion work as for any message, through the channel's message routes.
  Edits and reactions carry no `thread_id` of their own; they follow their target.
- Sending to a thread needs `SEND_MESSAGES_IN_THREADS` in the parent channel, not
  `SEND_MESSAGES`, so that a read-only channel can still have discussion threads. Slow mode,
  timeouts and host rules (§2.13–2.15) apply as in the channel. `thread_id` is host-assigned
  routing metadata that the outer signature does not cover: a malicious host could move a
  message between the threads of one channel, but not out of the channel and not alter content.
- Sending to an archived thread unarchives it (not if it is locked and the sender lacks
  `MANAGE_THREADS`: that fails with `MISSING_PERMISSION`).
- Mentions in a thread notify as in the channel; they count in the thread's `mention_count`,
  not the channel's.
- Deleting a thread deletes its messages, edits, reactions and attachments from the host.
  Deleting the message a thread started from does not delete the thread.

#### 2.18.3 Starting a thread

- **From a message** (`text` and `announcement` channels): needs `CREATE_THREADS`. The message
  must be a visible `kind: "message"` of that channel that is not itself in a thread; each
  message has at most one thread. The thread's `origin_message_id` is that message.
- **Forum post** (`forum` channels): needs `CREATE_THREADS`. The request carries the post's
  title as `name` and the post's first message as an envelope; the host creates the thread and
  the message in one step and sets `first_message_id`.

At most 1000 unarchived threads per channel (§7).

#### 2.18.4 Archive, lock and delete

- The owner of a thread, and members with `MANAGE_THREADS`, can rename and archive it. Only
  members with `MANAGE_THREADS` can lock or unlock it, delete it, or change the thread of
  somebody else. The owner can also delete their own thread.
- **Auto-archive.** A thread whose `last_activity_at` is older than `auto_archive_minutes` is
  *archived*. Hosts evaluate this lazily: they serve `archived: true` and do not send an
  event; clients can compute it from `last_activity_at`. Archived threads still hold their
  messages and can be read.
- **Unarchiving** is done by a patch, or by sending a message (§2.18.2).
- Deleting a channel deletes its threads. `thread.lock`, `thread.unlock` and `thread.delete`
  are recorded in the audit log (§2.12).

#### 2.18.5 Forum channels

A `forum` channel has no top-level messages: sending a message without `thread_id` fails with
`VALIDATION_FAILED`. Its content is its threads, listed newest activity first (§5.17.1). The
channel has an MLS group and permissions like a `text` channel; `CREATE_THREADS` is what lets
members post. The title (`name`) is plaintext to the host; the first message is encrypted.
Forum tags and filters are deferred (§10).

#### 2.18.6 Announcement channels

In an `announcement` channel only members with `POST_ANNOUNCEMENTS` (bit 29, §2.5.1) can send
top-level messages, in addition to `SEND_MESSAGES`. Everyone who can view the channel can read
them, react (`ADD_REACTIONS`) and, with `CREATE_THREADS` and `SEND_MESSAGES_IN_THREADS`,
discuss them in threads. `POST_ANNOUNCEMENTS` is not in the default `@everyone` permissions.
A separate permission was chosen over `MANAGE_MESSAGES` so that announcers need not be able to
delete other people's messages. Following an announcement channel from another community
(cross-posting) is deferred (§10).

#### 2.18.7 Read state

Each member has a read position per thread, separate from the channel's: `last_read_id` and
`mention_count` (mentions in messages after it), set with `PUT /threads/{tid}/read` (§5.17.3).
The host sends `thread.read_state.update` to the member's own devices. Thread messages do not
count towards the channel's `mention_count` or `last_read_id`. Thread read positions are shared
as read receipts (§2.10.1), with the same settings and one-way opt-out: when a member marks a
thread read and shares receipts, the host sends `thread.read.update` (§6.3.3),
`{ "thread_id", "channel_id", "fid", "last_read_id": ULID? }`, to the devices of the other members
who can see the channel (`null` retracts, e.g. after opting out), never to the reader's own devices
and not coalesced. `GET /threads/{tid}/read-positions` returns `{ "items": [{ "fid",
"last_read_id" }] }`, newest first, at most 200, without members who opted out. Clients show the
avatars as for channels.

#### 2.18.8 Federation

A member whose home is another server creates threads, posts and reads exactly like any
member (§3.2); `owner` is their FID.
