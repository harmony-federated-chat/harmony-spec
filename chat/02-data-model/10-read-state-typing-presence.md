<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.10 Read state, typing, presence

Read state (stored by the host per member and channel):
`{ "channel_id": ULID, "last_read_id": ULID?, "mention_count": number }`.
`mention_count` counts messages after `last_read_id` whose `mention_hints` name the member, a
role of the member, or `everyone` (if the author had `MENTION_EVERYONE`), excluding `silent`
messages (the host cannot see `silent`; senders of silent messages MUST send `mention_hints:
null`).

Typing: ephemeral, `{ "channel_id": ULID, "fid": FID, "until": ts }`, valid 8 seconds.

Presence: `{ "fid": FID, "status": "online" | "idle" | "dnd" | "offline" }`, tracked by each
host from the actor's gateway connections to that host. A client sets `invisible`, which others
see as `offline`.

A connection has no status until its first `presence.set` (§6.5) and does not count for the
actor's presence until then: others see what the actor's other connections give, else `offline`.
A client MUST send `presence.set` with the status the user wishes, also `online`, on each host,
right after `ready` and again after a resume: a resumed connection has no status either, as the
wish may have changed while it was down. A connection of a bot counts as `online` from the
start; a bot SHOULD send `presence.set` all the same, as a host may not know a bot of another
server as one. Being connected, which decides about push notifications (§2.21), does not depend
on the status. A host tells others about an actor's presence only when what they see changes.

A resumed session keeps its `focus` (§6.5), so the `presence.update` events of the time it was
down are replayed to it. A client MUST send `focus` again on a new session, and SHOULD after a
resume, as it may have changed meanwhile.

Typing and presence are plaintext metadata, not encrypted.

#### 2.10.1 Read receipts (v0.2)

A member's read position is stored by the host (above) and, until v0.2, only the member's own devices saw it. Read receipts make it
visible to the other people in the conversation:

- In a DM or group DM, to the other participants.
- In a community channel, to the members who can view that channel.

**Position.** `{ "fid": FID, "last_read_id": ULID, "read_at": ts }`: the last message the actor
marked read, and the time the position last moved forward. A position never moves backwards
(`PUT /channels/{cid}/read` already keeps the greater id). `read_at` is host time in
milliseconds.

**Opt-out (one-way).** Every actor has a setting `send_read_receipts` (default `true`) and, for
each DM, an optional override (`true`, `false` or none; none means "use the setting"). A
community channel uses the setting only. Opting out only stops the actor's own position being
shared. The host still stores it, for the actor's own devices (`GET /me/read-states`,
`read_state.update`), and the actor still receives everyone else's positions. There is no
reciprocity rule. The host enforces the setting, because the host publishes the positions: it
MUST NOT include a position of an actor whose effective setting is `false` in any route answer or
event. Effective setting for a DM: the override if there is one, otherwise the setting; for a
community channel: the setting.

**Per host.** Each host stores and enforces the settings of the actors on it. A client sends a
change of the setting to every host it uses (`PUT /me/read-receipts`, §5.8), and again to a host
it connects to later when the setting is off; the default (no row) is on.

**Message requests.** A DM that is still a message request (DM message requests, v0.2) shares no positions in either
direction: the host neither publishes nor returns them until the request is accepted. (Hosts
decide this in one place, `receipts_allowed(dm)`.)

**What others learn.** The host already knows the position (§3.4), so nothing new reaches the
host. The other members now learn when you last read a channel (`read_at`) and up to which
message. They learn nothing about which messages you opened between positions, and nothing about
channels you did not mark read. Members who turned receipts off are invisible in these lists, which
is also visible to a member as an absence (a client cannot tell "off" from "has not read").

**Events.** `read.update` (§6.3.3), `{ "channel_id", "fid", "last_read_id": ULID?, "read_at": ts? }`.
`last_read_id: null` retracts the actor's position (the actor opted out, or the DM stopped
sharing); clients remove it. In DMs the host sends it right away to the devices of every other
participant. In community channels the host sends it only to devices that focus the community (§6.5),
never to the actor's own device (those get `read_state.update`), and coalesces per channel and
actor: at most one `read.update` per channel and actor per 2 seconds, always carrying the latest
position (the first one goes out at once, later ones within the window are merged and sent when the
window ends). Clients always load positions on open, so a missed `read.update` only delays an avatar.

**State on open.** `GET /channels/{cid}/read-positions` (§5.8) returns the positions of the
channel, newest `read_at` first, at most 100 per page (default 50); clients page when the
conversation is small (DMs: one page) and take the first page for big channels. A client that
opens a channel loads the page and then applies `read.update` events.

**Display (client guidance).** A client shows a reader's avatar under the message at their
position, or if that message is gone or not loaded, under the latest loaded message not newer than
it; the avatar moves down as `read.update` arrives. The viewer's own position is never shown, and
a reader whose position is their own message is not shown (a message does not need a "seen by"
marker for its author; the marker appears under the other participants' messages). Avatars under
one message stack. In community channels a client shows at most 5 and then "+N", with the full list
(names and read times, from the positions it has) on click. Clients without avatars use initials.
