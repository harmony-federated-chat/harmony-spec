<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 8. Gateway

### 8.1 Service channel

Clients subscribe with core opcode 8 and service name `harmony-voice` on every host they hold a
`harmony-chat` subscription with ([chat §6.1](../chat/06-gateway.md#61-service-channel)), under the same rules. Opcodes are those of
[chat §6.2](../chat/06-gateway.md#62-opcodes) (0 Dispatch, 1 Command, 2 Command Error) with `"n": "harmony-voice"`. Unknown
dispatches are ignored; unknown commands get `UNSUPPORTED`.

After the Service Channel ACK the server sends `voice.ready` before any other `harmony-voice`
event. What happens while the host builds `voice.ready` is not lost: it is sent after it, in order,
so the client applies the events on top of the snapshot.

### 8.2 Dispatch events

Recipients: "viewers" are devices whose actor can view the channel (for a DM: its accepted
participants); "room" are the devices connected to the room.

| `t` | Recipients | `data` |
|---|---|---|
| `voice.ready` | the subscribing device | `{ "voice_states": [VoiceState], "calls": [Call], "self": VoiceState? }` for every voice channel and DM on this host the device can view. `self` is the device's own connection, if any. Each Call in `calls` also has `muted`, as `call.ring` carries it for this actor (§3.2), so a ring restored after a reconnect stays silent when it was muted. |
| `voice_state.update` | viewers | VoiceState: a join or any change. Also one for each connection in the voice channels an actor can view from now on, to that actor's subscribed devices, right after the `community.create` or `channel.create` that let the actor in. |
| `voice_state.remove` | viewers | `{ "channel_id", "connection_id", "fid", "session_id", "reason": "left" \| "replaced" \| "moved" \| "disconnected" \| "timeout" \| "media_failed" \| "permission" \| "channel_deleted" \| "call_ended" }` |
| `voice.disconnect` | the participant's device | `{ "channel_id", "connection_id", "reason" (as above, without "left"), "to_channel_id"?: ULID, "by"?: FID }` The host ended the device's connection. On `media_failed` (§4.7) the device joins the same room again, with a new connection and a new PeerConnection, after 1, 2 and 4 s; after three within 60 s it gives up. A `media_failed` for a connection no longer the device's is ignored. |
| `voice.speaking` | room | `{ "channel_id", "speaking": [connection_id], "active": connection_id? }` (§2.6, §4.6) |
| `rtc.offer`, `rtc.answer`, `rtc.candidate` | the participant's device | §4.2 |
| `rtc.tracks` | the participant's device | §4.3 |
| `rtc.layers` | the participant's device | §4.5 (optional) |
| `call.create`, `call.update` | viewers of the DM | Call |
| `call.end` | viewers of the DM | Call (with `ended_at`) |
| `call.ring` | the rung actor's devices | `{ "call": Call, "muted": bool }` (§3.2) |
| `call.ring_stop` | the rung actor's devices | `{ "channel_id", "call_id", "reason": "answered" \| "declined" \| "timeout" \| "cancelled" }` |
| `call.missed` | the rung actor's devices | `{ "channel_id", "call_id", "from": FID }` |

### 8.3 Commands

| `t` | `data` | Effect |
|---|---|---|
| `rtc.offer`, `rtc.answer`, `rtc.candidate` | §4.2 | Signalling. |
| `rtc.subscribe` | §4.5 | Layer selection. |

State changes (join, leave, mute, moderation, ringing) go over HTTP (§7) so they share the
permission checks and continuity rules of the REST API.

### 8.4 Ordering and replay

- Core guaranteed delivery (core §10.4) applies.
- `voice_state.*` and `call.*` events MUST NOT be dropped in a `Resumed` replay;
  `voice_state.update` MAY be collapsed to the latest value per `connection_id`.
- `voice.speaking`, `rtc.*` MAY be dropped from a replay: they are stale after a gap. After a
  resume the client restarts ICE (§4.7) if its PeerConnection is not connected, and the host
  sends a fresh `rtc.tracks`, `voice.speaking` and its outstanding `rtc.offer`, if any (same
  `seq` and SDP, §4.2 rule 4), to the resumed device; before that offer it sends its stored
  `rtc.answer` to the device's last offer, so a client whose answer was lost completes its own
  offer instead of rolling it back for the host's. The client likewise sends its own
  outstanding offer again unchanged on a resume or reconnect. Either side answers a repeated
  offer it has answered already with its stored answer, and ignores an answer to an offer that
  is no longer outstanding.
- A Command Error `RATE_LIMITED` for an `rtc.offer` is a delay, not a refusal: the host names
  `details.retry_after` (seconds), and the client rolls the offer back and makes the change
  again after that (10 seconds when it is missing, negative or not a number; a value is held
  between 1 and 60 seconds), as often as the host limits, without counting it
  towards the repeated `UNAVAILABLE` limit.
- For one connection, `voice_state.update` for a join is sent before any `rtc.tracks` naming it,
  and `rtc.tracks` without a track is sent before the `voice_state.remove` of its source.
