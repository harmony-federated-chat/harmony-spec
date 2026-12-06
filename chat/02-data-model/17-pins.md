<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.17 Pins (v0.2)

A channel, a DM or a group DM can have up to 50 *pinned* messages that members want to find
again.

```json
{
  "channel_id": "01JE7R5C...",
  "message_id": "01JE7S00...",
  "pinned_by": "alice@example.org",
  "pinned_at": 1764720100000
}
```

- **What the host stores.** Per pin: the channel id, the message id, who pinned it and when. The
  host already sees message ids and authors (§3.4), so a pin reveals no content. The pinned
  message stays what it was: an encrypted envelope.
- **Permission.** Pinning and unpinning need `PIN_MESSAGES` (bit 25, channel scope, §2.5.1) in a
  community channel. Members with `MANAGE_MESSAGES` can pin too, so that moderators who can
  delete messages need no extra grant. `PIN_MESSAGES` is not in the default `@everyone`
  permissions. In DMs and group DMs every participant has it (§2.5.1).
- **Limit.** At most 50 pins per channel (§7). A request that would exceed it fails with
  `LIMIT_REACHED`.
- **Which messages.** Only messages of `kind: "message"` in that channel can be pinned. Pinning
  an already pinned message is a no-op that returns the existing pin.
- **Deleting.** Deleting a message removes its pin; members learn it from `message.delete`.
- **Who sees pins.** Everyone who can view the channel, subject to the history rule of §3.4: a
  pin of a message older than a member's access is not served to them.
- **Events and audit.** Pinning and unpinning send `pin.add` and `pin.remove` (§6.3.7) to the
  viewers of the channel. In a community each is also recorded in the audit log (§2.12) as
  `message.pin` and `message.unpin`. DMs have no audit log.
- **Federation.** A member whose home is another server pins and reads pins on the host like
  any member (§3.2); the pin's `pinned_by` is their FID.
