<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 9. Federation and continuity

### 9.1 The host carries the media

- The host of a community ([chat §3.1](../chat/03-hosting-and-federation.md#31-hosts)) runs the SFU and TURN for all its voice channels; the
  host of a DM for its calls. There is no server-to-server media relay and no server-to-server
  voice protocol, just as there is none for chat ([chat §3.2](../chat/03-hosting-and-federation.md#32-members-from-other-servers)).
- A participant from another server joins with its FSAT on the host, gets TURN credentials from
  the host (§5.3), subscribes to the host's `harmony-voice` gateway, and connects its
  PeerConnection to the host's SFU directly. Its own home server sees none of it.
- The host checks such a participant's ID-Cert status as for chat writes ([chat §3.2](../chat/03-hosting-and-federation.md#32-members-from-other-servers)) before
  accepting a join, and ends its connection (reason `permission`) when the session is revoked.
- Media keys come from the media group, which already contains every member device whatever its
  home server, so remote participants need nothing extra.
- Push for rings (§3.5) is sent by the DM's host to the subscriptions the rung devices registered
  with that host ([chat §2.21.1](../chat/02-data-model/21-push-notifications.md#2211-push-subscription)).

### 9.2 Continuity (core §11)

Core §11.2.3 lets an extension name the non-sensitive operations of the availability profile.
Media is a live exchange with people already in the conversation, not a stored write, so it is
treated like sending a message in [chat §9.3](../chat/09-implementation-profile-v0-1.md#93-continuity-core-11), and starting or moderating calls is not:

- **Baseline profile:** no voice route and no voice gateway service.
- **Restricted profile:** read-only (core §11.2.2 forbids writes). The session may subscribe to
  the voice gateway and `GET` voice states and calls, so it sees who is in a room, but cannot
  join. A connection whose session enters the restricted profile is ended with reason
  `permission`.
- **Availability profile:** the session may join a voice channel or an existing live call, send
  and receive media, change its own mute and deafen state, decline a ring and leave. Its
  VoiceState carries `verification: "degradedContinuity"`, and clients show such a participant
  with the same "unverified" marker they use for degraded messages. It may not start a call
  that rings others, ring, or use moderation routes (`CONTINUITY_RESTRICTED`).

When the session returns to normal, the host sets `verification` to `currentVerified` and emits
`voice_state.update`; if the home server reports the session revoked, the host ends the
connection with reason `permission` (the media already exchanged cannot be taken back, as with
messages under core §11.4).
