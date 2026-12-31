<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.21 Push notifications and notification settings (v0.2)

A client that is not connected to the gateway cannot hear `message.create` or `mention`. A host
can wake it with a *Web Push* message (RFC 8030): the client gives the host the address of a
push service, and the host posts to it when something happened that the member wants to hear
about. The message is *content-free*: it says that something happened and where, never what.
The client then connects (or fetches) and reads the rest itself, end to end encrypted as usual.

#### 2.21.1 Push subscription

A device registers one subscription with each host it uses:

```json
{ "id": ULID, "session_id": "...", "endpoint": "https://push.example/...",
  "keys": { "p256dh": "<base64url, 65 bytes>", "auth": "<base64url, 16 bytes>" },
  "created_at": 1764723600000 }
```

- `endpoint` is the push service URL the browser or platform gave the client; it MUST be an
  `https` URL of at most 2048 bytes. The host refuses endpoints that name a loopback, private or
  link-local address literal, or `localhost` (operators MAY allow them for development).
- `keys.p256dh` is the client's P-256 ECDH public key (uncompressed point) and `keys.auth` its
  16 random bytes, as in RFC 8291; the client keeps the private key.
- There is one subscription per device (session) and host: registering again replaces the earlier
  one. A device may list and delete only subscriptions of its own actor.
- The host deletes a subscription when its session ends or the device is retired (§2.8), when
  the push service answers `404` or `410` (the subscription is gone).

Subscriptions are per host, like custom status (§2.19.3): a client registers with every host
whose communities or DMs it wants to be woken for, and the host sends the push itself. A push
service binds a subscription to one VAPID key (§2.21.2), so the client makes a separate push
subscription for each host, with that host's key. A guest
of another server is known to the host by the connection it makes, so the host has what it needs.
Home servers play no part: they never see push traffic of another host, and a host never learns
a member's subscriptions on other hosts.

#### 2.21.2 The host's VAPID key

The host has its own P-256 key pair (RFC 8292), generated when the host first needs it and kept
in its database. The public key is published at `GET /push/vapid-key` (§5.20). Clients give it to
the push service as the application server key when they subscribe. The host signs a short-lived
ES256 JWT (`aud` the origin of the endpoint, `exp` at most 12 hours ahead, `sub` the host's
`https://` URL) and sends it with each push in the `Authorization: vapid t=…, k=…` header.
A push service that has bound the subscription to the key refuses everything else.

#### 2.21.3 Notification settings

Each member keeps settings per community and per channel (DMs are channels) on the host:

```json
{ "level": "all" | "mentions" | "none" | null, "muted_until": 1764723600000 | null }
```

- `level` says what wakes the member. `null` means "inherit": a channel inherits from its
  community, a community from the default. Defaults: a community channel `mentions` (a mention
  is an `@user`, a role the member has, or `@everyone` the member may be pinged by, §2.10), a
  DM `all`.
- `muted_until` (ms since the epoch): until then nothing of that scope wakes the member. A mute
  on the community covers its channels; a mute on a channel covers that channel. A past value is
  as good as `null`. The value `0` is not special.
- Settings are stored on the host that serves the community or DM. A client keeps them in sync
  across the member's devices: every change is announced to the member's own devices with
  `notification_settings.update` (§6.3), and `GET /me/notification-settings` returns all of them.
- Settings steer pushes only. Unread and mention counts (§2.10.1) and gateway events are not
  affected. A client may use the same values for its own in-app sounds and badges.

#### 2.21.4 When the host sends a push

For a new message the host sends one push to each *device* of each recipient when all hold:

1. The recipient is a member who can see the channel and is not the author.
2. The device has a subscription and no live gateway connection to the host (a connected
   client gets the event and notifies itself).
3. The effective `level` allows it: `all`; `mentions` and the recipient is mentioned (§2.10); never for `none`.
4. The recipient is not muted (§2.21.3) and presence (§2.10) is not `dnd` on any connection of
   the actor to this host. (A device that is not connected cannot set `dnd` itself; the host uses
   what it knows.)
5. The host has not sent a push for that device and channel in the last 30 seconds (*coalescing*;
   the 30 s window is the default and MAY be changed by the operator). A mention or DM is
   delivered even inside the window when the previous push was only `message`.

If rule 5 alone held a message back, the host SHOULD send one more push for that device and channel
when the window ends, so that the last messages of a burst are told too. Its kind is the most
urgent of what was held back. The host checks rules 1 to 4 again at that time, and leaves out
what was deleted meanwhile and what the member has read: in the channel by its read marker, in a
thread by the thread's. It sends nothing if nothing is left, and the kind and `thread` (§2.21.5) are
those of what is left. This push starts a new window, so there are at
most two in any window. What waits for the end of a window MAY be kept in memory only, and be lost
when the host restarts.

A message in a thread wakes only the members it mentions. Edits, deletions, reactions and
webhook messages (§2.20) are not pushed in v0.2. The kinds `call` and `call_end` (incoming calls)
are defined by [harmony-voice](../../harmony-voice.md) §3.5.

#### 2.21.5 The payload

The payload is JSON, encrypted for the subscription as RFC 8291 describes (`aes128gcm`, record
size 4096, no padding beyond the delimiter byte), and at most this large when decrypted:

```json
{ "v": 1, "kind": "message" | "mention" | "dm", "community_id": ULID?, "channel_id": ULID, "thread": true? }
```

`thread` is present, and `true`, when the push tells of a mention in a thread of the channel. The
payload does not say which thread. A client that names messages in notifications, and does not
read threads for them, shows only the kind of such a push.

It MUST NOT contain message text, names, the sender, counts or anything else. The host sends
the headers `TTL: 3600`, `Urgency: high` and `Topic` set to a hash of the channel id (so a newer
push replaces a waiting one). The urgency is `high` for a plain `message` too: it is only pushed to
a member who asked for it, and a phone that sleeps holds back anything less until it is picked up.

A client MAY fetch the message itself when a push arrives, also while its app is closed, and name
the writer and the text in the notification. It then:

- checks the message as it does for display: it decrypts it, verifies the signature and the device,
  and follows blocks, mutes, edits and deletions. A persona is shown as the persona, never as its
  account, unless the persona has expired and the client shows the account then (§2.11.4). A message
  request is told without its text.
- changes nothing: apart from a key trial (core §6.8) it sends only `GET` requests, moves no read
  marker, and stores no MLS state. It MAY process commits it has not seen, on a copy of the state
  that it then drops. Where a key trial ends the device's earlier session at a host, it makes one
  only while no other instance of the client can use that session.
- asks the author's home server for the certificates and approvals of their devices, as it does while
  the app is open. That server thereby learns the device's address, and that the message was
  delivered, also while the app is closed. The client SHOULD keep the answers for as long as they are
  valid, and contacts no address that the push itself names.
- shows the text without formatting, with spoilers hidden, and loads no pictures from other places.
- shows only the kind of the push if any of this fails or takes more than a few seconds.
- SHOULD let the user choose that notifications show the name only, or neither name nor text.

#### 2.21.6 Delivery, retries and removal

The host sends in the background and never delays the sender of the message. It tries at most 5
times: after a network error or a `5xx` it waits 5 s, 30 s, 2 min and 10 min; after `429` or
`503` it waits at least the push service's `Retry-After` (at most 1 hour). `404` and `410` delete
the subscription at once; other `4xx` count as failures and are not retried (`413` means the
host has a bug). A push that has failed is kept as a pending job in the database (with the number
of attempts made and the time of the next one), so it survives a restart of the host; the host
sends it when it is due, and drops it after the fifth attempt, once its TTL (1 hour after the
push was made) has passed, or when its subscription is deleted. A push is still a hint, never a
guarantee. Webhook messages (§2.20) wake members like any other message, always as `message`.
