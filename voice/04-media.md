<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 4. Media and signalling

### 4.1 SFU model

- Each participant has exactly one WebRTC PeerConnection (RFC 8829 JSEP, RFC 8834, DTLS-SRTP per
  RFC 5764) with the room's host, `max-bundle` (RFC 9143) and `rtcp-mux` on one transport. It
  carries the participant's own tracks (send) and the tracks of every other participant (receive).
- The SFU forwards RTP packets without decoding or re-encoding them. It MAY rewrite SSRCs,
  sequence numbers and timestamps (to switch simulcast layers seamlessly) and terminates RTCP
  (NACK, PLI, receiver reports, transport-wide congestion control) per hop. It MUST NOT alter
  the RTP payload.
- Payloads are SFrame ciphertext (§6). The SFU only uses the clear parts: RTP headers, header
  extensions and the clear prefix of §6.3.
- Peer-to-peer media between clients is not used, not even for 1:1 DM calls: every call goes
  through the host's SFU, so behaviour, NAT traversal and privacy (participants never learn each
  other's IP addresses) are the same in all rooms.

### 4.2 Signalling

Signalling uses the `harmony-voice` gateway service channel (§8) of the room's host. Every
message names the `connection_id`; the host rejects messages for a connection that is not the
sending device's current one with Command Error `NOT_FOUND`.

| Command / event | `data` |
|---|---|
| `rtc.offer` (both ways) | `{ "connection_id", "sdp": string, "seq": number }` |
| `rtc.answer` (both ways) | `{ "connection_id", "sdp": string, "seq": number }` (the `seq` of the offer it answers); from the client also `{ "connection_id", "seq": number, "error": string }`: the client cannot apply that host offer (rule 4) |
| `rtc.candidate` (both ways) | `{ "connection_id", "candidate": string?, "sdp_mid": string? }` (trickle ICE, RFC 8838; `candidate: null` means end of candidates) |

Rules:

1. After a successful join, the client sends the first `rtc.offer`. It contains the client's
   send tracks (§4.3) and nothing to receive; `seq` starts at 1 and each side increments its own
   counter for every offer it sends.
2. The host answers, then sends its own `rtc.offer` whenever the set of tracks the participant
   should receive changes (someone joins, leaves, starts or stops a camera or screen share).
   The host announces which receive track belongs to whom with `rtc.tracks` (§4.3) *before*
   the offer that adds them.
3. The client sends a new `rtc.offer` to add or remove its own tracks (starting a camera or
   screen share) and for an ICE restart (§4.7).
4. Glare follows the "perfect negotiation" pattern (W3C WebRTC §10.7): the client is polite,
   the host impolite. A host that receives an offer while its own is outstanding ignores it; a
   client that receives an offer while its own is outstanding rolls its own back, answers, and
   offers again afterwards.
   No offer stays unanswered forever, and none is given up because of silence: the other side
   may have applied it, and a new offer would put new `mid`s in its m-lines. An offer that was
   sent is sent again unchanged (same `seq` and SDP) until it is answered: after a gateway
   resume or a new gateway connection of the device that keeps its room connection (§4.7; the
   host sends it after the fresh `rtc.tracks`), and whenever it has not been answered for 10
   seconds. The host keeps ignoring client offers while its own is outstanding. Duplicates are
   handled idempotently: a side that receives again an offer it has answered (same `seq`) sends
   its stored answer again without applying the offer twice; an `rtc.answer` for an offer that
   is no longer outstanding (a duplicate, or one for an offer already answered) is ignored
   without an error. An offer is rolled back only when it is refused: a client offer the host
   ignores or refuses (glare, rule 5), or an answer that says it was not applied. An
   `rtc.answer` refused by validation (`VALIDATION_FAILED`: an unreadable SDP, `mid`s that do
   not match the offer, or an `error` that is not a string) leaves the host's offer
   outstanding, to be sent again; its refusal carries `details.seq`, and a client whose answer
   was refused (that `seq`) answers that offer anew when it comes again. An answer that passed
   validation but that the host's media stack then refuses ends the connection with
   `media_failed` (below).
   When negotiation cannot converge, the media connection is ended and the client joins anew
   (a new connection and PeerConnection), never patched with a new offer that changes `mid`s:
   a client that cannot apply a host offer answers it with `rtc.answer` carrying `error` (a
   string, no `sdp`, and the offer's `seq`; the same offer sent again gets the same refusal);
   the host ends the connection with reason `media_failed` (§4.7) when that `seq` is its
   outstanding offer, and ignores it otherwise. The host also ends it with `media_failed` when
   its offer is still unanswered a timeout after its third resend (40 seconds after it was
   first sent), and when its media stack refuses an answer it had accepted as matching the
   offer. Resends count only while the device has its gateway connection: the resend that
   follows a resume or a new gateway connection (§4.7) starts the count anew, so the device
   gets all three after it is back.
5. The host validates every client offer: at most one `audio`, one `camera`, one `screen` and
   one `screen_audio` send track, codecs of §4.4, the simulcast rules of §4.5, and `VIDEO` for
   video (§2.5). It refuses an offer it cannot accept with Command Error `VALIDATION_FAILED`
   (`details.reason`), after which the client keeps its previous local description. Every
   refusal of an `rtc.offer` carries the refused offer's `details.seq`; a client ignores a
   refusal whose `seq` is not its outstanding offer (a late refusal of an offer it already
   rolled back under rule 4 must not touch the next one).
6. The host's SDP uses ICE lite (§5.1) and offers only its own host candidates (§5.1); TURN is
   the client's business (§5.2).
7. Offers and answers are at most 64 KiB; signalling commands are limited to 50 per 10 seconds per
   connection (`RATE_LIMITED`).

### 4.3 Tracks

Send tracks are identified by the SDP `a=mid` of their transceiver and declared in the client's
offer with an `a=msid` whose track id is one of `audio`, `camera`, `screen` or `screen_audio`
(the stream id is the `connection_id`). The kinds:

| Track | Media | Notes |
|---|---|---|
| `audio` | Opus | The microphone. Sent for the whole connection; muted clients send DTX silence or nothing. |
| `camera` | VP8, simulcast | §4.5. |
| `screen` | VP8, one layer or simulcast | 1920×1080 at most; 30 fps, 60 fps when the sender's bandwidth estimate allows it (§4.5). |
| `screen_audio` | Opus | The shared window's or desktop's audio, where the platform can capture it. Only with `screen`. |

The host tells each participant which receive transceiver carries what with the dispatch:

```json
{ "t": "rtc.tracks", "data": { "connection_id": "<receiver's>", "tracks": [
  { "mid": "3", "source": "<sender connection_id>", "fid": "bob@other.example",
    "session_id": "...", "track": "camera" } ] } }
```

`tracks` lists all receive tracks currently mapped; a track missing from a later list is gone.
Clients MUST attribute decrypted media only to the participant named here, and MUST check it
against the sender identity in the SFrame key id (§6.5).

### 4.4 Codecs and RTP features

| Item | Requirement |
|---|---|
| Opus (RFC 7587) | REQUIRED, 48 kHz. `useinbandfec=1` SHOULD be negotiated; DTX MAY be used. Senders SHOULD use constant bitrate (`cbr=1`) for `audio`, because packet sizes of variable-rate speech leak content to the SFU (§6.6). Default 64 kbit/s for `audio`, up to 128 kbit/s stereo for `screen_audio`. |
| VP8 (RFC 7741) | REQUIRED for every client and host, and the only video codec in v0.1. |
| H.264, VP9, AV1 | OPTIONAL in later versions. A codec MAY be used only when §6.3 defines its clear prefix; v0.1 defines none for them, so hosts MUST NOT negotiate them. |
| RTX (RFC 4588), NACK, PLI | REQUIRED for video. |
| Transport-wide congestion control (`transport-cc` extension and feedback) | REQUIRED. |
| Header extensions | `urn:ietf:params:rtp-hdrext:sdes:mid`, `...:sdes:rtp-stream-id`, `...:sdes:repaired-rtp-stream-id`, `...:ssrc-audio-level` (RFC 6464, REQUIRED on every `audio` packet, with the voice activity bit), transport-wide sequence numbers. Encrypted header extensions (RFC 6904) are not used: the SFU needs them. |
| Audio processing | Clients SHOULD apply echo cancellation, noise suppression and automatic gain control to the microphone (browsers: the `getUserMedia` constraints; desktop: an equivalent such as WebRTC APM). |

### 4.5 Simulcast and layer selection

- A `camera` track MUST be sent as simulcast (RFC 8853) with 2 or 3 layers, `rid`s `q`, `h` and
  `f` (lowest to highest), each layer at half the width and height of the next: for a 1280×720
  camera, `f` 1280×720, `h` 640×360, `q` 320×180. A camera of at most 640×360 sends `q` and `h`
  only. Recommended maximum bitrates: `q` 150 kbit/s, `h` 500 kbit/s, `f` 1.5 Mbit/s at 30 fps.
- A `screen` track MAY be sent as simulcast with layers `h` and `f`; it SHOULD be when sent at
  60 fps. `f` is at most 1920×1080, at most 6 Mbit/s. Senders lower the frame rate before the
  resolution under congestion (WebRTC `degradationPreference: "maintain-resolution"`).
- Receivers choose, per received video track, the highest layer they want with the command:

  ```json
  { "t": "rtc.subscribe", "data": { "connection_id": "...",
    "tracks": [ { "mid": "3", "layer": "h" }, { "mid": "5", "layer": "off" } ] } }
  ```

  `layer` is `q`, `h`, `f` or `off` (paused: the SFU forwards nothing). Default: `q` for
  `camera`, `f` for `screen`. Clients SHOULD pick by the rendered size (thumbnail `q`, tile `h`,
  focused or full screen `f`) and pause tracks that are not visible.
- The SFU forwards, per receiver and track, the highest layer that is at most the requested one,
  that the sender is currently sending, and that fits the receiver's bandwidth estimate. It
  switches layers only at keyframes (so the receiver's decoder starts each layer at a keyframe and needs no rewriting of the VP8 PictureID or TL0PICIDX, which the SFU leaves untouched, §4.1), requests a keyframe from the sender (PLI) when it needs one,
  and sends at most one PLI per layer per second (counting only PLIs actually sent). A sender
  that pauses (a screen that does not change sends no frames) keeps its forwarded layer: the
  SFU does not drop a layer for idleness alone. A paused sender SHOULD repeat its last picture
  at least every 0.5 s, and MUST answer a keyframe request with a keyframe of its last picture
  without waiting for a new capture.
- Senders adapt their layers to their uplink estimate; the SFU MAY ask a sender to stop a layer
  nobody receives (by not requesting it). How the sender is told is implementation-defined in
  v0.1 (e.g. RTCP or the `rtc.layers` hint below); a sender that ignores the hint stays
  conforming.
- Optional hint from the host: `rtc.layers` `{ "connection_id", "mid", "active": ["q","h"] }`,
  the layers of the participant's own send track some receiver currently wants.

### 4.6 Active speaker

Besides the speaking set (§2.6), the host tracks the room's *active speaker*: the speaking
participant with the highest average level over the last 2 seconds, changed at most once every
1.5 seconds. It is sent with `voice.speaking` as `active`. Clients use it to choose the large
tile in speaker view; they MAY ask the SFU for layer `f` of the active speaker's camera and `q`
of the others.

### 4.7 Connection loss and reconnect

- The connection is bound to the device's gateway connection to the host (§2.3). If that gateway
  connection closes and the device has no gateway connection again (resumed, core §10.5, or a
  new one with the same session) within 30 seconds, the host ends the connection with reason
  `timeout`. A resumed gateway connection, or a new subscription of the same device within that
  time, keeps the room connection and rebinds it; the host then resends `rtc.tracks`,
  `voice.speaking`, its stored answer to the device's last offer and then its outstanding offer
  (§4.2 rule 4, §8.4).
- A connection whose media peer failed for good (an unrecoverable DTLS or ICE error), or whose
  negotiation cannot converge (§4.2 rule 4), is ended with reason `media_failed` at once, and
  the host refuses its offers; the client joins the same room again (a new connection, new
  PeerConnection and new media keys), without telling the app it was disconnected. It waits 1,
  2 and 4 seconds before its first, second and third such rejoin of the room; after three
  within 60 seconds, or when a rejoin fails, it gives up and tells the app the call ended
  (`media_failed`). A `media_failed` for a connection that is no longer the device's is
  ignored, and a rejoin the user superseded meanwhile (left, or joined another room) gives
  its new connection back.
- If ICE disconnects, the client restarts ICE with a new `rtc.offer` (with new ICE credentials);
  the host keeps the connection for 30 seconds without media before it ends it with reason
  `timeout`.
- After a gateway reconnect that could not resume, the client checks its VoiceState in the new
  `voice.ready`; if it is gone, it joins again (a new connection and new media keys).
- A client that joins again after a loss, a failed media or a move uses the user's current
  `self_mute` and `self_deaf`, not those of its first join, and applies a change the user makes
  meanwhile to the new connection.
