<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.13 Slow mode (v0.2)

A channel's `slowmode_seconds` (§2.4) is the least time between two messages of one member in
the channel. The host enforces it, because it sees when envelopes arrive (§3.4):

- It applies to `kind: "message"` envelopes only, not to edits and reactions.
- The host keeps the time of each member's last accepted message per channel. A message
  arriving earlier than `slowmode_seconds` after it is refused with `SLOWMODE` (§5.1) and
  `details.retry_after` (whole seconds, rounded up) and a `Retry-After` header. A retry of an
  accepted envelope (same `client_ref`, §2.9.1) is answered with the stored envelope as usual
  and does not count.
- Members whose permissions in the channel include `MANAGE_MESSAGES` or `MANAGE_CHANNELS`
  (and so the owner and administrators) are not limited. The slow mode of a channel is set with
  `PATCH /channels/{cid}` by `MANAGE_CHANNELS` and recorded in the audit log.
- Slow mode is per member, not per device: a second device of the same member shares the timer.
- Clients show a countdown in the composer from the time of their own last message (or from
  `retry_after` of a refusal) and do not send before it ends. The host is the authority.
