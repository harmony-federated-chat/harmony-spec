<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 3. DM and group-DM calls

A call is the room of a `dm` or `group_dm` channel. It is hosted, and its media carried, by the
DM's host ([chat §3.1](../chat/03-hosting-and-federation.md#31-hosts)). Its media group is the DM's MLS group ([chat §4.3.5](../chat/04-encryption/03-groups-and-scopes.md#435-dm-groups)): only accepted
participants can join or be rung.

### 3.1 Call object

```json
{
  "id": "01JE7T2B...",
  "channel_id": "01JE7R9D...",
  "started_by": "alice@example.org",
  "started_at": 1764723600000,
  "ended_at": null,
  "ringing": ["bob@other.example"],
  "participants": ["alice@example.org"],
  "joined": ["alice@example.org"],
  "declined": [],
  "missed": []
}
```

| Field | Type | Notes |
|---|---|---|
| `id` | ULID | |
| `channel_id` | ULID | The DM channel. |
| `started_by` | FID | |
| `started_at`, `ended_at` | ts, ts? | `ended_at` is `null` while the call is live. |
| `ringing` | FID[] | Participants of the DM being rung now. |
| `participants` | FID[] | Actors connected now (their VoiceStates have the detail). |
| `joined` | FID[] | Everyone who was connected at some point. |
| `declined` | FID[] | Actors who declined. |
| `missed` | FID[] | Actors whose ringing timed out or was cancelled without them joining. |

A live call is announced with `call.create` and `call.update`; an ended one with `call.end`
(§8.2). The `ready` dispatch of `harmony-voice` includes the live calls of the device's DMs.

### 3.2 Starting a call and ringing

Joining a DM channel that has no live call (§2.3) starts one. The join body MAY carry
`"ring": false` to start a call without ringing (default `true`). With ringing, the host puts every
other accepted participant into `ringing` and sends `call.ring` (§8.2) to each of their devices
that has a `harmony-voice` subscription on this host, plus a push (§3.5).

A call never exists without a participant: when the starter's connection has ended before the call
would be created, no call is created and nobody is rung. An actor who has blocked the one ringing
is not rung (in a `dm` and a `group_dm`) and is not told.

`call.ring` carries `muted: true` when the rung actor has muted the DM or its notification level
is `none` ([chat §2.21.3](../chat/02-data-model/21-push-notifications.md#2213-notification-settings)), or has presence `dnd`. Clients show a muted ring silently (a badge
on the call, no sound, no system notification). Clients without push support still learn about
rings while connected.

`POST /channels/{id}/call/ring` (§7) rings participants again: with `"fids"` a subset of the
accepted participants who are not connected, without it all of them. Any connected participant
may ring. A participant is rung at most once per 10 seconds per call, and one who has declined
(§3.3) at most once per 60 seconds. Ringing an actor again moves them out of `declined` and
`missed` into `ringing`, so that a call record never lists one actor as declined and joined.
`muted` of `call.ring` and of the `ready` calls (§8.2) is computed the same way.

### 3.3 Accept, decline, timeout

- **Accept.** A rung actor accepts by joining the call (§2.3) from any device. The host removes
  them from `ringing`, sends `call.ring_stop` with reason `answered` to all their devices (and a
  `call_end` push, §3.5), and adds them to `participants` and `joined`.
- **Decline.** `POST /channels/{id}/call/decline` removes the caller's actor from `ringing`, adds
  it to `declined`, and sends `call.ring_stop` with reason `declined` to its devices. In a `dm`,
  the other participant's client shows "declined".
- **Timeout.** A participant still in `ringing` 60 seconds after its last ring is removed from
  it, added to `missed`, and gets `call.ring_stop` with reason `timeout` and `call.missed` (§8.2).
- **Cancel.** When the last participant leaves while others are still ringing, ringing stops with
  reason `cancelled` and those actors are added to `missed`.

### 3.4 Ending a call and call records

A call ends when its last participant leaves, or when only one participant has been connected
for 5 minutes while nobody was ringing. The host then disconnects that participant (reason
`call_ended`), sets `ended_at`, and emits `call.end`.

Hosts keep ended calls as call records and serve them with `GET /channels/{id}/calls` (§7),
newest first, for at least 90 days. Records hold only the fields of §3.1; they are plaintext to
the host, as the host already sees who is in a call. Clients show records in the DM timeline at
`started_at` ("Call, 12 minutes", "Missed call from Alice"), interleaved with messages by time.
Hosts do not create chat messages for calls (they cannot: messages are E2EE).

### 3.5 Push notifications for calls

This section fills the kind `call` that [chat §2.21.4](../chat/02-data-model/21-push-notifications.md#2214-when-the-host-sends-a-push) reserved. A host that implements push
([chat §2.21](../chat/02-data-model/21-push-notifications.md#221-push-notifications-and-notification-settings-v02)) MUST send call pushes as follows; a host without push sends none.

When an actor starts being rung, the host sends one push to each of the actor's devices that has
a subscription and no live gateway connection to the host, unless the ring is muted (§3.2).
Coalescing ([chat §2.21.4](../chat/02-data-model/21-push-notifications.md#2214-when-the-host-sends-a-push) rule 5) does not apply. The payload is:

```json
{ "v": 1, "kind": "call", "channel_id": ULID, "call_id": ULID }
```

with `Urgency: high`, `TTL: 60` and `Topic` set to the first 24 bytes of the SHA-256 of the call id, base64url without padding (32 characters, the most RFC 8030 §5.4 allows). When ringing stops for
that actor (answered, declined, timeout, cancelled), the host sends each device that got a
`call` push:

```json
{ "v": 1, "kind": "call_end", "channel_id": ULID, "call_id": ULID }
```

with the same `Topic` (it replaces a waiting `call` push), `Urgency: high` and `TTL: 60`. A client
that receives `call_end` closes the incoming-call notification; after a timeout or cancel it MAY
show a "missed call" notification instead. Like every push, the payload carries no names. The
client fetches the call (`GET /channels/{id}/call`) to show who is calling.
