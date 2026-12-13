<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# harmony-voice Extension Specification

| Detail | Value |
|---|---|
| Name | harmony-voice |
| Kind | p2 app extension (polyproto-core §13.1) |
| Namespace | `harmony-voice` (see §1.2) |
| Version | `v0.1.0` (draft, 2026-12-13) |
| Base path | `/.p2/harmony-voice/v0/` |
| Gateway service channel | `harmony-voice` |
| Depends on | polyproto-core `1.0.0-beta.16` ([core.md](https://polyproto.org/docs/protocols/core)); [harmony-chat](harmony-chat.md) `0.1.0` |
| Uses | WebRTC ([RFC 8825](https://www.rfc-editor.org/rfc/rfc8825)), SFrame ([RFC 9605](https://www.rfc-editor.org/rfc/rfc9605)), TURN ([RFC 8656](https://www.rfc-editor.org/rfc/rfc8656)), MLS exporter ([RFC 9420](https://www.rfc-editor.org/rfc/rfc9420) §8.5) |

Semantic Versioning 2.0.0 is used to version this document (core §13.3).

harmony-voice adds voice channels, DM and group-DM calls, cameras and screen sharing to
harmony-chat. Media goes through a selective forwarding unit (SFU) run by the server that hosts
the community or DM, and is end-to-end encrypted with SFrame, keyed from the MLS group the chat
extension already keeps for that conversation.

The parts are in [`voice/`](voice/). Section numbers are stable. "chat §4.3" means §4.3 of the
harmony-chat specification; a bare "§4.3" means this document.

## Contents

- [1. Scope and conventions](voice/01-scope-and-conventions.md)
  - [1.1 Scope](voice/01-scope-and-conventions.md#11-scope)
  - [1.2 Namespace](voice/01-scope-and-conventions.md#12-namespace)
  - [1.3 Conventions and terms](voice/01-scope-and-conventions.md#13-conventions-and-terms)
  - [1.4 Architecture overview (informative)](voice/01-scope-and-conventions.md#14-architecture-overview-informative)
- [2. Voice channels and voice state](voice/02-voice-state.md)
  - [2.1 Voice channels](voice/02-voice-state.md#21-voice-channels)
  - [2.2 Voice state](voice/02-voice-state.md#22-voice-state)
  - [2.3 Joining and leaving](voice/02-voice-state.md#23-joining-and-leaving)
  - [2.4 Self mute, deafen, camera and screen](voice/02-voice-state.md#24-self-mute-deafen-camera-and-screen)
  - [2.5 Permissions and moderation](voice/02-voice-state.md#25-permissions-and-moderation)
  - [2.6 Speaking indicator](voice/02-voice-state.md#26-speaking-indicator)
- [3. DM and group-DM calls](voice/03-calls.md)
  - [3.1 Call object](voice/03-calls.md#31-call-object)
  - [3.2 Starting a call and ringing](voice/03-calls.md#32-starting-a-call-and-ringing)
  - [3.3 Accept, decline, timeout](voice/03-calls.md#33-accept-decline-timeout)
  - [3.4 Ending a call and call records](voice/03-calls.md#34-ending-a-call-and-call-records)
  - [3.5 Push notifications for calls](voice/03-calls.md#35-push-notifications-for-calls)
- [4. Media and signalling](voice/04-media.md)
  - [4.1 SFU model](voice/04-media.md#41-sfu-model)
  - [4.2 Signalling](voice/04-media.md#42-signalling)
  - [4.3 Tracks](voice/04-media.md#43-tracks)
  - [4.4 Codecs and RTP features](voice/04-media.md#44-codecs-and-rtp-features)
  - [4.5 Simulcast and layer selection](voice/04-media.md#45-simulcast-and-layer-selection)
  - [4.6 Active speaker](voice/04-media.md#46-active-speaker)
  - [4.7 Connection loss and reconnect](voice/04-media.md#47-connection-loss-and-reconnect)
- [5. ICE and TURN](voice/05-ice-and-turn.md)
  - [5.1 The SFU's ICE](voice/05-ice-and-turn.md#51-the-sfus-ice)
  - [5.2 TURN](voice/05-ice-and-turn.md#52-turn)
  - [5.3 TURN credentials](voice/05-ice-and-turn.md#53-turn-credentials)
- [6. Media encryption (SFrame)](voice/06-encryption.md)
  - [6.1 Overview](voice/06-encryption.md#61-overview)
  - [6.2 Key derivation](voice/06-encryption.md#62-key-derivation)
  - [6.3 Frame format and clear prefix](voice/06-encryption.md#63-frame-format-and-clear-prefix)
  - [6.4 Epoch changes during a call](voice/06-encryption.md#64-epoch-changes-during-a-call)
  - [6.5 Receiving and verification](voice/06-encryption.md#65-receiving-and-verification)
  - [6.6 What the server can and cannot see](voice/06-encryption.md#66-what-the-server-can-and-cannot-see)
  - [6.7 Labels](voice/06-encryption.md#67-labels)
- [7. HTTP API](voice/07-http-api.md)
- [8. Gateway](voice/08-gateway.md)
  - [8.1 Service channel](voice/08-gateway.md#81-service-channel)
  - [8.2 Dispatch events](voice/08-gateway.md#82-dispatch-events)
  - [8.3 Commands](voice/08-gateway.md#83-commands)
  - [8.4 Ordering and replay](voice/08-gateway.md#84-ordering-and-replay)
- [9. Federation and continuity](voice/09-federation-and-continuity.md)
  - [9.1 The host carries the media](voice/09-federation-and-continuity.md#91-the-host-carries-the-media)
  - [9.2 Continuity (core §11)](voice/09-federation-and-continuity.md#92-continuity-core-11)
- [10. Limits](voice/10-limits.md)
- [11. Conformance](voice/11-conformance.md)
  - [11.1 Test cases](voice/11-conformance.md#111-test-cases)
  - [11.2 Key derivation vectors](voice/11-conformance.md#112-key-derivation-vectors)
- [12. Decisions and open questions](voice/12-decisions-and-open-questions.md)
