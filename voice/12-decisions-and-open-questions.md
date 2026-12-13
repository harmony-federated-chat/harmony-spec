<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 12. Decisions and open questions

### 12.1 Decisions (2026-12-13)

1. The host of the community or DM carries the media; users of other servers connect to it
   directly. No server-to-server media relay (§9.1).
2. The SFU is built into the Harmony server (Rust, str0m), on one media port; this document stays
   SFU-agnostic (§1.4).
3. Media is end-to-end encrypted from v0.1 with SFrame, keyed from the MLS exporter of the scope's
   existing group (scope group for voice channels, DM group for calls), per epoch. No per-call
   group (§6).
4. Clients before the beta: web and desktop.
5. TURN is bundled: coturn in the compose stack, TURNS on 5349 and UDP/TCP 3478, short-lived
   credentials by TURN REST shared secret. The SFU also takes ICE over UDP and TCP on its own
   port (§5).
6. Discord-style joining: click to join, stay connected while reading text, a call panel (mute,
   deafen, camera, screen share, leave), participants shown in the channel list; who is speaking only to the call's participants (VQ8).
7. Desktop media stack in pure Rust: str0m, cpal, Opus, VP8 (libvpx), PipeWire camera and screen
   through xdg-desktop-portal on Linux.
8. Limits: 25 per voice channel; camera simulcast with 2–3 layers; screen share up to 1080p30,
   1080p60 when bandwidth allows (§10).
9. DM and group-DM calls with ringing, incoming-call push, accept and decline, missed calls (§3).
10. Desktop on Linux and Windows for the beta (Windows: WASAPI, Media Foundation,
    Windows.Graphics.Capture). macOS follows after the beta.
11. Desktop audio processing with WebRTC APM: echo cancellation, noise suppression, gain control.

Not in v0.1: push-to-talk, stage and podium modes, server-to-server media relay, TURN on 443
via SNI, text in voice channels, recording, per-sender media signatures, codecs other than Opus
and VP8.

Technical choices made while writing this draft (not product choices): every call goes through
the SFU, also 1:1 (§4.1); one PeerConnection with perfect negotiation, client polite (§4.2);
VP8 only, with an authenticated clear prefix so the SFU can switch layers (§6.3); the connection
id in the SFrame key derivation against counter reuse on rejoin (§6.2); state over HTTP,
signalling over the gateway (§8.3); availability-profile sessions may join but not ring (§9.2).

### 12.2 Product decisions (Henrik, 2026-12-13)

These were open questions of the draft; each is now decided as stated.

**VQ1. Call records on the host.** The host stores who called whom, when and for how long for at
least 90 days, in plaintext (§3.4), so the DM timeline can show calls and missed calls on every
device. *Decided:* yes. Alternative: the caller's client posts an encrypted "call" message into
the DM, and the host keeps no records beyond the live call.

**VQ2. One room per actor per host.** Joining from a second device moves the user there (§2.3),
as in Discord. *Decided:* yes. Alternative: allow several devices (e.g. phone for audio, laptop
for screen share).

**VQ3. Server mute and deafen persist** across leave and rejoin until a moderator clears them
(§2.2), as in Discord. *Decided:* yes.

**VQ4. Role hierarchy for voice moderation.** Muting, deafening and moving need the target to be
below the moderator (§2.5), like kicks. Discord does not check this for voice. *Decided:* check.

**VQ5. Ring and idle timings.** Ring 60 s; a call with one participant and nobody ringing ends
after 5 minutes (§3.3, §3.4). *Decided:* these values.

**VQ6. Silent rings.** A muted DM, notification level `none` or `dnd` gives a silent ring and no
push (§3.2). *Decided:* yes. Alternative: calls always ring, as many phone apps do.

**VQ7. Default voice permissions.** `CONNECT`, `SPEAK` and `VIDEO` go to `@everyone` of new and
existing communities (§2.1). *Decided:* yes.

**VQ8. Who sees speaking indicators.** Room participants only, not members who have the community open
(§8.2). *Decided:* no: only the room's participants get `voice.speaking`; others see who is in
the channel (voice states) but not who is talking. The host knows voice activity anyway (§6.6).

**VQ9. Per-sender media authentication.** SFrame with a group key lets any member of the media
group forge another member's media if it can also get the SFU to forward it (§6.5). *Decided:*
acceptable for v0.1; a later version can add per-sender signatures over frames.
