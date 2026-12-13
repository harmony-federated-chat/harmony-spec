<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 10. Limits

Servers MUST NOT exceed the room limit (it bounds SFU load and the key-switch cost of §6.4). Other
limits are defaults that servers MAY raise; (c) marks those operators can configure.

| Item | Default |
|---|---|
| Participants per voice channel | 25 (c, may be lowered, not raised in v0.1) |
| Participants per call | the DM's participants (at most 10, [chat §7](../chat/07-limits.md)) |
| Rooms per actor per host | 1 (§2.3) |
| Send tracks per participant | 1 `audio`, 1 `camera`, 1 `screen`, 1 `screen_audio` |
| Camera | simulcast, 2–3 layers, `f` at most 1280×720 at 30 fps (c) |
| Screen share | at most 1920×1080; 30 fps, 60 fps when bandwidth allows; at most 6 Mbit/s |
| Audio bitrate | `audio` at most 128 kbit/s (default 64), `screen_audio` at most 128 kbit/s |
| Signalling | 50 commands per 10 s per connection; SDP at most 64 KiB |
| `voice.speaking` | at most 5 per second per room |
| Ringing | 60 s per ring; a participant rung at most once per 10 s per call |
| Lone participant in a call | ended after 5 min alone with nobody ringing |
| Connection setup | ICE and DTLS done within 30 s of the join |
| Media or gateway loss | connection ended after 30 s |
| TURN credentials | 1 hour (c), at most 24 hours; `GET /ice-servers` 10 per minute per session |
| Call records | kept at least 90 days (c) |
