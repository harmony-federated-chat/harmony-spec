<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 6. Media encryption (SFrame)

### 6.1 Overview

All media is end-to-end encrypted, in every room, with no opt-out and nothing shown to users
beyond the encryption states of [chat §4.10](../chat/04-encryption/10-failure-handling-and-user-facing-states.md#410-failure-handling-and-user-facing-states). Each encoded audio or video frame is encrypted
with SFrame ([RFC 9605](https://www.rfc-editor.org/rfc/rfc9605)) before packetization and decrypted after depacketization
(browsers: `RTCRtpScriptTransform`, or encoded insertable streams where only those exist).
DTLS-SRTP still protects each hop; SFrame is what keeps the content from the SFU.

The keys come from the MLS exporter of the room's *media group*:

| Room | Media group |
|---|---|
| `voice` channel | The scope group of the channel ([chat §4.3.1](../chat/04-encryption/03-groups-and-scopes.md#431-group-kinds), §2.1), i.e. the community's group for that set of members. |
| Call in a `dm` or `group_dm` | The DM's group ([chat §4.3.5](../chat/04-encryption/03-groups-and-scopes.md#435-dm-groups)). |

There is no per-call MLS group. Every device in the media group can derive the room's keys; who
may actually receive media is enforced by the host (only participants get forwarded media). A
device that is not yet in the group's roster (waiting for its Welcome) can join the room but
cannot decrypt; its client shows the room as "connecting" until it has the epoch secret.

While the media group is held ([chat §4.2.7](../chat/04-encryption/02-mls-profile.md)), a client
sends no media and tells the user why. It goes on when the hold ends; in the same epoch it
continues its frame counter and MUST NOT start it again.

The SFrame cipher suite is `AES_128_GCM_SHA256_128` (`0x0004`, RFC 9605 §4.5). Clients MUST
support it and MUST NOT use another in v0.1.

### 6.2 Key derivation

For a media group at epoch `e`, a room with channel id `channel_id`, and a sender with MLS leaf
index `leaf` (in epoch `e`) and connection `connection_id`:

```
epoch_secret = MLS-Exporter("harmony-voice.v0 sframe", channel_id, 32)
base_key     = HKDF-Expand-SHA256(epoch_secret,
                 "harmony-voice.v0 sender" || 0x00 || uint32_be(leaf) || connection_id, 32)
KID          = leaf * 256 + (e mod 256)
(sframe_key, sframe_salt) = derive_key_salt(KID, base_key)        // RFC 9605 §4.4.2
```

- `channel_id` and `connection_id` are the ASCII bytes of the ULIDs (26 bytes each). Strings in
  quotes are ASCII without a terminator.
- MLS-Exporter is RFC 9420 §8.5 with the group's ciphersuite ([chat §4.2.1](../chat/04-encryption/02-mls-profile.md#421-ciphersuite)).
- This is the MLS scheme of RFC 9605 §5.2 with two changes: the exporter context binds the
  secret to one room, because a scope group can serve several voice channels; and the sender key
  includes the connection id, because a device that leaves and rejoins within one epoch starts
  its SFrame counter again and MUST NOT reuse a key with an old counter.
- A sender keeps one SFrame counter (CTR) per `base_key`, starting at 0, shared by all its
  tracks and simulcast layers, and MUST NOT let it wrap.

Test vectors for `base_key` and `KID` are in §11.2.

### 6.3 Frame format and clear prefix

The SFU needs a few bytes of each video frame to switch layers (the keyframe flag and, on
keyframes, the resolution). Each codec therefore has a *clear prefix* that stays unencrypted but
is authenticated:

| Codec | Clear prefix |
|---|---|
| VP8 | 10 bytes of a keyframe, 3 bytes of a delta frame (the frame tag and, on keyframes, the start code and dimensions, RFC 6386 §9.1). |
| Opus | 1 byte (the TOC byte, RFC 6716 §3.1). |

The transmitted frame is:

```
clear_prefix || SFrame header || SFrame ciphertext (with tag)
```

where the SFrame ciphertext encrypts the rest of the frame and `clear_prefix` is passed to SFrame
as metadata (RFC 9605 §4.4.3), so it is part of the AAD. A frame shorter than its clear prefix is
not a valid frame of its codec (every VP8 frame has the 3-byte frame tag, every keyframe the
10-byte start, every Opus packet the TOC byte): the sender MUST drop it, and the receiver MUST
drop a transmitted frame shorter than its clear prefix plus an SFrame header and tag. The prefix
length is thus always known from the codec and the first byte. Codecs not listed here MUST NOT be used
(§4.4).

### 6.4 Epoch changes during a call

The media group changes epoch whenever anyone in it joins, leaves or updates (every commit of
[chat §4.4](../chat/04-encryption/04-delivery-service-and-membership-changes.md#44-delivery-service-and-membership-changes)), usually while a call is running.

- A sender switches to the new epoch's keys as soon as it has processed the commit.
- A receiver keeps the keys of the previous epochs of the room for 10 seconds after it moved past
  them, and at most 3 past epochs ([chat §4.2.2](../chat/04-encryption/02-mls-profile.md#422-group-configuration) `max_past_epochs`).
- A receiver that gets a frame whose KID names an epoch newer than its own catches up the group
  (pending `mls.commit`, [chat §6.4](../chat/06-gateway.md#64-ordering-and-delivery)) and MAY buffer up to 500 ms of such frames; it drops the
  rest. It never decrypts with a guessed key.
- A device removed from the media group (kicked, banned, lost `VIEW_CHANNEL`, left the DM) has
  its connection ended by the host before or with the commit (§2.1); it cannot derive the new
  epoch's keys.
- When a voice channel's scope changes (§2.1), participants switch to the new group once they
  are in it; receivers try the new group's keys first and those of the old group for 10 seconds.

### 6.5 Receiving and verification

For a received frame on a track, the receiver:

1. Reads the KID, splits it into `leaf = KID div 256` and the epoch's low byte, and resolves the
   epoch among the epochs it holds (current and kept past ones). Unknown epoch: §6.4.
2. Checks that `leaf` in that epoch's ratchet tree is the device (`fid`, `session_id`) that
   `rtc.tracks` named as the track's source (§4.3). On mismatch it drops the frame, and after
   repeated mismatches shows the participant's media as not verified (the SFU swapped streams).
3. Derives the key from the source's `connection_id` and decrypts. A failure drops the frame.
4. Checks the frame's CTR against the replay window of that sender key (RFC 9605 §9.3), only
   after it authenticated. A receiver MUST keep, per sender key (`leaf`, `connection_id`, epoch),
   the CTRs received: it MUST drop a frame whose CTR was received before, or is 2048 or more
   below the highest CTR received (a window of 2048 CTRs, the highest included; the counter is
   shared by all of the sender's tracks and layers, about 250 a second with several of them, so
   the window is about 8 s), and MUST accept
   a CTR inside the window that was not yet received (reordering). The window starts empty for
   each epoch, so a new epoch (new key) resets it. A dropped replay is not a verification
   failure: it MUST NOT count toward "not verified" (step 2).

SFrame with a group key authenticates the group, not the sender (RFC 9605 §9.5): any member of
the media group could forge a frame for another member's KID. Media is therefore attributed to a
participant by the host's track mapping and checked against the KID, but is not signed per
sender in v0.1 (§12).

### 6.6 What the server can and cannot see

The host and its SFU **cannot** see or hear audio, video or screen content, nor the shared
window's audio.

They **can** see: who is in which room, when and for how long; the voice state flags (mute,
deafen, camera, screen); audio levels and voice activity (RFC 6464, needed for the speaking
indicator), and so when each participant speaks; frame sizes and timing of all tracks (variable
bitrate audio leaks some speech content through packet sizes, hence the CBR recommendation of
§4.4); video resolution, frame rate, keyframes and codec; participants' IP addresses and those of
their TURN allocations; call records (§3.4). The host holds no device in any media group, so it
cannot derive keys. Limit: every member of a voice channel's scope group (§2.1) can derive that channel's media keys, including members without `CONNECT` and those server-deafened; `CONNECT` and `server_deaf` are enforced only by the SFU's forwarding, not cryptographically, and per-channel keys are not part of v0.1. A malicious host can drop, delay or swap streams, the last of which §6.5
detects. It cannot replay a frame the receiver already received, nor one older than the replay
window of §6.5 step 4: the receiver drops it. It can still replay a frame the receiver has not
received (for instance one it held back), within the window.

### 6.7 Labels

| Item | Value |
|---|---|
| MLS exporter label | `harmony-voice.v0 sframe` (context: the 26 ASCII bytes of the channel id; output 32 bytes) |
| HKDF info, sender base key | `harmony-voice.v0 sender` `0x00` uint32 leaf `connection_id` |
| SFrame cipher suite | `0x0004` `AES_128_GCM_SHA256_128` |
| KID | `leaf * 256 + (epoch mod 256)` |
