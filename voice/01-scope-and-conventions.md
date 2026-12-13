<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 1. Scope and conventions

### 1.1 Scope

harmony-voice defines real-time audio, video and screen sharing for harmony-chat
conversations:

- voice channels (channel type `voice`, reserved by [chat §2.4](../chat/02-data-model/04-channels.md#24-channels)) in communities, Discord-style: a
  member clicks to join, stays connected while reading other channels, and leaves explicitly;
- calls in DMs and group DMs, with ringing, accept and decline, and missed calls;
- per-participant state: self mute and deafen, server mute and deafen, moving members, a speaking
  indicator, and camera and screen share flags;
- signalling over the gateway, the SFU media model, ICE and TURN;
- end-to-end media encryption with SFrame, keyed from the existing MLS group of the conversation.

It does not define push-to-talk, stage or podium modes, server-to-server media relay, recording,
or text chat inside voice channels (§12). It changes no core route and no harmony-chat behaviour
except where [chat §2.4](../chat/02-data-model/04-channels.md#24-channels), [chat §2.5](../chat/02-data-model/05-permissions.md#25-permissions), [chat §4.3.2](../chat/04-encryption/03-groups-and-scopes.md#432-scope-identifier) and [chat §2.21](../chat/02-data-model/21-push-notifications.md#221-push-notifications-and-notification-settings-v02) point here.

### 1.2 Namespace

The namespace short name is `harmony-voice`. It is used as the gateway `n` value and in route
paths (`/.p2/harmony-voice/v0/...`, core §13.5). The full namespace URI follows chat Q1.

Servers implementing this extension MUST implement harmony-chat `0.1.0` and MUST list
`harmony-voice` with version `0.1.0` in their core capabilities response (core §5.7). A client
MUST NOT offer voice features on a host that does not list it.

### 1.3 Conventions and terms

Key words, data types and encodings are those of [chat §1.3](../chat/01-scope-and-conventions.md#13-conventions) and [chat §1.4](../chat/01-scope-and-conventions.md#14-data-types-and-encodings). The HTTP
conventions, auth classes and error format are those of [chat §5.1](../chat/05-http-api/01-conventions.md#51-conventions). Terms of [chat §1.3](../chat/01-scope-and-conventions.md#13-conventions)
(host, provider, device, scope) keep their meaning. Additional terms:

| Term | Meaning |
|---|---|
| Room | A voice channel, or the call of a DM or group DM. Media is exchanged only within one room. |
| Call | The live room of a `dm` or `group_dm` channel (§3). A DM channel has at most one call at a time. |
| Participant | A device connected to a room. An actor is a participant through at most one device per host (§2.3). |
| Connection | One participant's stay in a room, from join to leave, identified by a host-generated ULID `connection_id`. Rejoining makes a new connection. |
| SFU | The selective forwarding unit of the host. It receives each participant's media and forwards it to the other participants without decoding it. |
| Track | One media stream a participant sends: `audio`, `camera`, `screen` or `screen_audio` (§4.3). |
| Layer | One simulcast encoding of a video track: `q` (quarter), `h` (half) or `f` (full) (§4.5). |
| Media group | The MLS group whose exporter keys a room's media: the scope group of a voice channel, or the DM group of a call (§6.1). |

### 1.4 Architecture overview (informative)

```
 client A ──HTTPS + gateway (state, signalling)──► host ◄── gateway ── client B
    │                                               │
    └──── one PeerConnection (DTLS-SRTP, ICE) ────► SFU ◄──── PeerConnection ── client B
          (via TURN when direct UDP/TCP fails)  (built into the host)
```

A client joins a room over HTTP (§2.3), then negotiates one WebRTC PeerConnection with the host's
SFU over the `harmony-voice` gateway channel (§4.2). It sends its own tracks on that connection
and receives everyone else's. Every media frame is encrypted with SFrame before it leaves the
sender and decrypted only by the receivers (§6), so the SFU forwards ciphertext. The SFU may be
built into the server (Harmony's choice) or run beside it; this document does not depend on
which, as long as the behaviour seen by clients is the one specified here.
