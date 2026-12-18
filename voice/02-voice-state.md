<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 2. Voice channels and voice state

### 2.1 Voice channels

A `voice` channel is a community channel ([chat §2.4](../chat/02-data-model/04-channels.md#24-channels)) created with `POST /communities/{id}/channels`
and `"type": "voice"` like any other channel. A host that implements harmony-voice MUST accept
it (it no longer answers `UNSUPPORTED`); a host that does not MUST keep rejecting it with
`UNSUPPORTED`.

- A voice channel has a name (1–100 characters, any case and spaces allowed), a `parent_id`,
  `position`, `overwrites` and `inherit_overwrites` like a text channel. `topic` is allowed.
  `slowmode_seconds` does not apply.
- A voice channel belongs to a scope ([chat §4.3.2](../chat/04-encryption/03-groups-and-scopes.md#432-scope-identifier)) computed exactly as for `text` channels, and its
  `group_id` is the scope group. A voice channel with no `VIEW_CHANNEL` overwrites therefore uses
  the same MLS group as the community's public text channels. The host creates or moves the group
  per [chat §4.3.4](../chat/04-encryption/03-groups-and-scopes.md#434-creating-a-scope-group) and [chat §4.3.6](../chat/04-encryption/03-groups-and-scopes.md#436-permission-changes-and-scope-rebuilds).
- A voice channel holds no messages in v0.1. `POST /channels/{id}/messages` on it returns
  `UNSUPPORTED`.
- Deleting a voice channel disconnects every participant (`voice.disconnect`, reason
  `channel_deleted`). A participant whose `VIEW_CHANNEL` or `CONNECT` is lost (role change,
  overwrite change, kick, ban, timeout, leaving the community) is disconnected with reason
  `permission` within 5 seconds.
- When a voice channel's scope id changes during a call, its media group changes; participants
  switch keys as for an epoch change (§6.4).

Default permissions: a new community's `@everyone` role gets `CONNECT | SPEAK | VIDEO` added to
the chat defaults ([chat §2.5.1](../chat/02-data-model/05-permissions.md#251-permission-bits)). A host that starts supporting harmony-voice adds these three bits
to the `@everyone` role of existing communities once, so voice works there; admins can remove
them again.

### 2.2 Voice state

The host keeps one VoiceState per connection:

```json
{
  "channel_id": "01JE7R5C...",
  "community_id": "01JE7R2V...",
  "connection_id": "01JE7T0A...",
  "fid": "alice@example.org",
  "session_id": "s-4f1c...",
  "self_mute": false,
  "self_deaf": false,
  "server_mute": false,
  "server_deaf": false,
  "suppress": false,
  "camera": true,
  "screen": false,
  "screen_audio": false,
  "joined_at": 1764723600000,
  "verification": "currentVerified"
}
```

| Field | Type | Notes |
|---|---|---|
| `channel_id` | ULID | The voice channel, or the DM channel of the call. |
| `community_id` | ULID? | `null` in calls. |
| `connection_id` | ULID | Host-generated per join (§1.3). Used as an input to the media keys (§6.2). |
| `fid`, `session_id` | FID, string | The participating device. |
| `self_mute`, `self_deaf` | bool | Set by the participant (§2.4). `self_deaf` implies `self_mute`: the host sets `self_mute` to `true` while `self_deaf` is `true`. |
| `server_mute`, `server_deaf` | bool | Set by moderators (§2.5). Always `false` in calls. |
| `suppress` | bool | The participant lacks `SPEAK` in the channel (§2.5). |
| `camera`, `screen`, `screen_audio` | bool | The participant is sending that track (§4.3). Set by the host from the negotiated tracks, never by a client field. |
| `joined_at` | ts | |
| `verification` | string | `currentVerified`, or `degradedContinuity` while the session is in the availability profile (§9.2). |

A participant is *audible* when none of `self_mute`, `server_mute` and `suppress` is set. A
participant *hears* when neither `self_deaf` nor `server_deaf` is set.

The host MUST enforce `server_mute`, `suppress` and `server_deaf` in the SFU: it forwards no
audio (`audio` and `screen_audio` tracks) from a participant that has `server_mute` or `suppress`,
and none to a participant that has `server_deaf`. `self_mute` and `self_deaf` are honoured by the
client (it stops sending, or stops playing); the SFU additionally forwards no `audio` track from a
participant with `self_mute`. `self_mute` silences only the microphone: a participant who mutes
while sharing a screen with sound keeps sending `screen_audio`, and the SFU keeps forwarding it
(as in Discord). `server_mute` and `suppress` silence both.

Server mute and deafen are stored per member and community, not per connection: they persist
across leaves and joins until a moderator clears them, as in Discord. They do not end when the
member leaves the community, and are cleared if the member is banned.

### 2.3 Joining and leaving

A device joins with `POST /channels/{id}/voice` (§7). The host checks, in this order:

1. The channel is `voice`, `dm` or `group_dm`, else `UNSUPPORTED`.
2. The device can view the channel; for `voice`, the actor is not timed out in the community and
   has `CONNECT` (`MISSING_PERMISSION`, `details.permission: "CONNECT"`); for a DM, the actor is an accepted participant
   ([chat §3.3.1](../chat/03-hosting-and-federation.md#33-finding-people-and-dms)) and not blocked by the other participant of a `dm` (`NOT_FOUND`).
3. The device has a live subscription to the `harmony-voice` gateway service channel on this host
   (`GATEWAY_REQUIRED`, 409). The connection is bound to that gateway connection (§4.7).
4. The channel has a media group (`GROUP_PENDING`, as in [chat §4.3.4](../chat/04-encryption/03-groups-and-scopes.md#434-creating-a-scope-group)) and the device is in its
   desired set `D(g)` (`NOT_ENTITLED`): an unapproved device cannot join.
5. The room has fewer than 25 participants (§10), else `LIMIT_REACHED`
   (`details.limit: "room_participants"`). The actor's own existing connection, which this join
   replaces, is not counted, so a full room can be rejoined from a second device.
6. The session is not in the restricted or baseline continuity profile (§9.2).

If the actor already has a connection on this host (in any room, from any device), the host ends
that connection first (`voice.disconnect` with reason `replaced` to the old device, then
`voice_state.remove`). An actor is thus in at most one room per host. Clients SHOULD also leave a
room on another host before joining one, so a user is in one room at a time; hosts cannot see
each other's rooms.

On success the host creates the VoiceState with `self_mute` and `self_deaf` from the request,
`server_mute` and `server_deaf` from the member's stored values, and `suppress` from `SPEAK`;
emits `voice_state.update` (§8.2); and returns the VoiceState, the TURN credentials (§5.3) and
the room's current VoiceStates. Within a call, joining is also how a ringing participant accepts
(§3.3), and joining a DM channel without a call starts one (§3.2).

The client then negotiates the PeerConnection (§4.2). The host ends the connection with reason
`timeout` if ICE and DTLS have not completed within 30 seconds of the join.

A device leaves with `DELETE /channels/{id}/voice` or by closing its gateway connection (§4.7).
The host stops forwarding the participant's media, removes the VoiceState and emits
`voice_state.remove`.

### 2.4 Self mute, deafen, camera and screen

`PATCH /channels/{id}/voice/me` with any of `self_mute`, `self_deaf` updates the caller's own
VoiceState and emits `voice_state.update`. Setting `self_deaf: false` does not clear `self_mute`
by itself; a client that unmutes on undeafen sends both.

Cameras and screen shares are started and stopped by renegotiation (§4.2): adding a `camera` or
`screen` track and stopping it. The host sets `camera`, `screen` and `screen_audio` from the
tracks it receives and emits `voice_state.update` on every change. Starting a video track needs
`VIDEO` in the channel (§2.5); calls always allow it.

### 2.5 Permissions and moderation

The permission bits reserved by [chat §2.5.1](../chat/02-data-model/05-permissions.md#251-permission-bits) mean, resolved per channel with the rules of [chat §2.5](../chat/02-data-model/05-permissions.md#25-permissions):

| Bit | Name | Meaning in a voice channel |
|---|---|---|
| 18 | `CONNECT` | Join the channel (§2.3). Also needs `VIEW_CHANNEL`. |
| 19 | `SPEAK` | Be audible. Without it the participant joins with `suppress: true` and the SFU drops its audio. |
| 20 | `VIDEO` | Send `camera` and `screen` tracks. Without it the host rejects such tracks in negotiation (§4.2) and the SFU drops them. |
| 21 | `MUTE_MEMBERS` | Set and clear `server_mute` of others. |
| 22 | `DEAFEN_MEMBERS` | Set and clear `server_deaf` of others. |
| 23 | `MOVE_MEMBERS` | Move a participant to another voice channel, or disconnect them. |

In DMs and group DMs every participant implicitly has `CONNECT`, `SPEAK` and `VIDEO`, and nobody
has bits 21–23.

Moderation goes through `PATCH /channels/{id}/voice/{fid}` (§7) with any of:

- `server_mute` (needs `MUTE_MEMBERS` in the participant's current channel),
- `server_deaf` (needs `DEAFEN_MEMBERS`),
- `channel_id`: move to another voice channel of the same community, or `null` to disconnect
  (needs `MOVE_MEMBERS` in the current channel; for a move, also in the target, and the moved
  member must have `CONNECT` there; the room limit applies).

The target must be below the caller in the role hierarchy ([chat §2.3](../chat/02-data-model/03-roles.md#23-roles)), else `ROLE_HIERARCHY`;
the owner and `ADMINISTRATOR` follow the chat rules. `server_mute` and `server_deaf` may also be set
for a member who is not connected (`PATCH /communities/{id}/members/{fid}/voice`, §7); they apply
at the next join.

A move ends the participant's connection (`voice_state.remove`, reason `moved`): the host sends
the moved device `voice.disconnect` with reason `moved` and `to_channel_id`, and the client then
joins the target channel with a new connection (§2.3), new `connection_id` and new media keys
(§6.2). The join checks `CONNECT` like any other; the move already required it in the target. A
client that does not join stays out. Every moderation action writes an
audit entry ([chat §2.12](../chat/02-data-model/12-audit-log.md#212-audit-log-v02)) with `target_type` `member` and `action`
`voice.mute` (`changes`: `{ "server_mute": { "old", "new" } }`), `voice.deafen` (`server_deaf`),
`voice.move` (`{ "channel_id": { "old", "new" } }`) or `voice.disconnect` (`{ "channel_id" }`).

### 2.6 Speaking indicator

The host derives speaking from the RFC 6464 audio level header extension that senders attach to
every audio packet (§4.4); it never decodes audio. A participant is *speaking* when it is audible
and its level stays above -50 dBov in at least 3 of the last 10 packets of the `audio` track
(about 60 ms of 200 ms), and stops speaking after 400 ms below that. The host emits
`voice.speaking` (§8.2) with the set of speaking connections of a room when it changes, at most
5 times a second per room. Only the room's participants receive it (§12.2 VQ8); their clients show it in the call view and the channel list.

A participant's own client SHOULD show its own indicator from its local microphone level, without
waiting for the host.
