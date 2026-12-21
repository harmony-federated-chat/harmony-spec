<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 11. Conformance

### 11.1 Test cases

Each case is a MUST-level behaviour with its expected result. Server cases (S) can be run
against a host with scripted clients; client cases (C) against a client with a scripted host or
SFU. Implementations name the case id in the test that covers it, so a coverage matrix can be
built from the test names.

**State and permissions**

| Id | Setup and action | Expected |
|---|---|---|
| S-1 | Host without harmony-voice; create a `voice` channel. | `501 UNSUPPORTED`. |
| S-2 | Host with harmony-voice; create a `voice` channel with no overwrites in a community with a public text channel. | `201`; its `group_id` equals the text channel's. |
| S-3 | Join a voice channel without `CONNECT`. | `403 MISSING_PERMISSION`, `details.permission` `CONNECT`. |
| S-4 | Join without a `harmony-voice` gateway subscription. | `409 GATEWAY_REQUIRED`. |
| S-5 | Join from an unapproved device. | `409 NOT_ENTITLED`. |
| S-6 | 26th join to a voice channel. | `400 LIMIT_REACHED`, `details.limit` `room_participants`. |
| S-7 | Join; then join another voice channel on the same host from another device of the same actor. | Old device gets `voice.disconnect` reason `replaced`; viewers get `voice_state.remove` then `voice_state.update` for the new one. |
| S-8 | Join with `self_deaf: true, self_mute: false`. | VoiceState has `self_mute: true`. |
| S-9 | Join without `SPEAK`. | `suppress: true`; no audio from the participant reaches others. |
| S-10 | Offer a `camera` track without `VIDEO`. | Command Error `VALIDATION_FAILED`; `camera` stays `false`. |
| S-11 | Moderator with `MUTE_MEMBERS` sets `server_mute`; target leaves and rejoins. | Rejoined VoiceState still has `server_mute: true`; SFU forwards none of its audio. |
| S-12 | `server_deaf` set on a participant. | The participant receives no audio packets. |
| S-13 | Mute a member whose highest role is not below the caller's. | `403 ROLE_HIERARCHY`. |
| S-14 | Move with `MOVE_MEMBERS` to a channel where the target lacks `CONNECT`. | `403 MISSING_PERMISSION`. |
| S-15 | Move a participant to a channel where it has `CONNECT`. | Target gets `voice.disconnect` reason `moved` with `to_channel_id`; its join there, as a new connection, succeeds. |
| S-16 | Remove a participant's `VIEW_CHANNEL` by an overwrite. | Within 5 s: `voice.disconnect` reason `permission`. |
| S-17 | Delete a voice channel with participants. | Each gets `voice.disconnect` reason `channel_deleted`. |
| S-18 | Close a participant's gateway connection without resuming. | After 30 s (± 2 s): `voice_state.remove` reason `timeout`. |
| S-19 | Join and never complete ICE. | After 30 s: connection ended, reason `timeout`. |
| S-20 | Post a message to a voice channel. | `501 UNSUPPORTED`. |
| S-21 | Moderation action. | One audit entry with the action of §2.5. |

**Calls**

| Id | Setup and action | Expected |
|---|---|---|
| S-30 | Alice joins a `dm` with Bob, no live call. | `call.create`; Bob's devices get `call.ring` with `muted: false`. |
| S-31 | As S-30 with `ring: false`. | Call created, no `call.ring`. |
| S-32 | Bob declines. | `call.ring_stop` reason `declined` to Bob's devices; Call `declined` has Bob. |
| S-33 | Bob does not answer. | After 60 s: `call.ring_stop` reason `timeout`, `call.missed`; Call `missed` has Bob. |
| S-34 | Bob joins from his laptop while his phone rings. | Both of Bob's devices get `call.ring_stop` reason `answered`. |
| S-35 | Alice leaves while Bob is still rung. | `call.ring_stop` reason `cancelled`; `call.end`; Bob in `missed`; record in `GET /calls`. |
| S-36 | Bob has the DM muted. | `call.ring` has `muted: true`; no push. |
| S-37 | Bob's device has a push subscription and no gateway connection. | One push `{v:1, kind:"call"}` with `TTL: 60`, `Urgency: high`; after ringing stops, one `call_end` push with the same `Topic`. Neither carries names. |
| S-38 | Only Alice in a call, nobody rung, 5 min. | Alice disconnected reason `call_ended`; `call.end`. |
| S-39 | Pending (not accepted) DM request participant joins. | `404 NOT_FOUND`. |

**Media and signalling**

| Id | Setup and action | Expected |
|---|---|---|
| S-50 | Client offers Opus `audio` and 3-layer VP8 simulcast `camera`. | Answer accepts; `camera: true` in VoiceState. |
| S-51 | Client offers H.264 only for `camera`. | `VALIDATION_FAILED`. |
| S-52 | Second participant joins. | First participant gets `rtc.tracks` naming the new `audio` (and `camera`) before the host's `rtc.offer` that adds them. |
| S-53 | Host offer outstanding, client offer arrives. | Host ignores the client offer; the client's renegotiation succeeds after it answers. |
| S-54 | Receiver subscribes `q` for a camera. | SFU forwards only the `q` layer's packets (by SSRC/rid). |
| S-55 | Receiver subscribes `off`. | No packets for that track. |
| S-56 | Receiver switches `q` → `f`. | SFU sends a PLI to the sender; the first forwarded `f` frame is a keyframe. |
| S-57 | Audio level −20 dBov for 300 ms, then −127 dBov. | `voice.speaking` lists the connection, then (≥ 400 ms later) not. |
| S-58 | Forwarded RTP payloads. | Byte-identical to what the sender sent (SFrame untouched). |
| S-59 | ICE over TCP only (UDP blocked). | Connection succeeds via the SFU's passive TCP candidate. |
| S-60 | `GET /ice-servers`. | Credentials verify as `HMAC-SHA1(secret, username)`; `username` expiry ≤ 24 h ahead and contains no FID. |
| S-61 | Allocate on the bundled TURN and create a permission for `127.0.0.1` or a private address other than the SFU's. | Refused (`403 Forbidden IP`). |

**Encryption (clients)**

| Id | Setup and action | Expected |
|---|---|---|
| C-1 | Key derivation inputs of §11.2. | `base_key` and `KID` equal the vectors. |
| C-2 | Two connections of the same device in the same epoch. | Different `base_key` (vectors 2 and 3). |
| C-3 | Sender sends VP8 keyframe and delta frame. | First 10 resp. 3 bytes equal the plain frame; the rest is SFrame; tampering with a clear byte makes decryption fail. |
| C-4 | Commit to the media group during a call. | Sender's KIDs switch to the new epoch; receiver decrypts frames of both epochs for 10 s, none of an epoch older than 3 past. |
| C-5 | Frame whose KID leaf is not the device `rtc.tracks` names for the track. | Dropped; not rendered. |
| C-6 | Frame for an epoch the receiver does not have yet. | Receiver fetches commits; does not render garbage. |
| C-7 | Device kicked from the community during a call. | Its connection ends; frames of later epochs are undecryptable for it. |
| C-8 | Joining device not yet in the roster. | Client shows "connecting", sends no media until it has the epoch secret. |
| C-9 | Frame replayed (same CTR twice), one 2048 CTRs below the highest, a frame 1000 CTRs late (decrypts once), a jump larger than the window, and reordered frames within the window. | Replays and too-old frames dropped, not counted as "not verified"; reordered new frames decrypt; a new epoch starts with an empty window. |

### 11.2 Key derivation vectors

`epoch_secret` = bytes `00 01 02 … 1f` (32 bytes) in every vector; the MLS exporter step itself is
covered by RFC 9420 test vectors, and SFrame encryption from `base_key` and `KID` by those of
RFC 9605 Appendix C.

| # | `leaf` | `connection_id` | epoch | `base_key` (hex) | `KID` |
|---|---|---|---|---|---|
| 1 | 0 | `01JE7T0A0000000000000000AB` | 0 | `d350511ca0f5420c2a13f9ad72eb322dd47cbe285ea4c0958f99338af81a473d` | 0 |
| 2 | 5 | `01JE7T0A0000000000000000AB` | 300 | `10ce6b43bc375109e525759941df972c69951745c43dce46adc92d99cb29b349` | 1324 (`0x52c`) |
| 3 | 5 | `01JE7T0B0000000000000000CD` | 300 | `6ee5aa8d2355a5b0ec1dd6ae4bcb609e2ed73cf5c7f4b140709522d0604e61e4` | 1324 (`0x52c`) |
| 4 | 70000 | `01JE7T0A0000000000000000AB` | 255 | `4be0e3d0f0ec7ddbcad5cab1882d51fe84f31b15cc1fdcbd6500543eeb2c9835` | 17920255 (`0x11170ff`) |
