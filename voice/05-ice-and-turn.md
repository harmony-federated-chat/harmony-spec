<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 5. ICE and TURN

### 5.1 The SFU's ICE

- The SFU is an ICE-lite agent (RFC 8445 §2.5). Clients are full ICE agents and always the
  controlling side.
- The SFU listens on one UDP port and one TCP port, on every public address of the host. Using
  the same number for both is RECOMMENDED. All rooms and participants share these ports; the
  SFU tells connections apart by ICE username (STUN `USERNAME`).
- The host's SDP offers host candidates for both: UDP, and passive TCP (ICE-TCP, RFC 6544,
  `tcptype passive`, RFC 4571 framing). Operators configure the public addresses to advertise
  when the SFU runs behind NAT or in a container (Harmony: the server's public IP setting).
- Clients that cannot reach the SFU directly use TURN (§5.2). Browsers cannot use ICE-TCP to
  arbitrary ports in every network, so TURN over TLS on 5349 is the fallback of last resort.

### 5.2 TURN

A host that implements harmony-voice SHOULD offer a TURN server (RFC 8656) to its clients: its own
or one it shares a secret with by the TURN REST convention of §5.3. Harmony's default deployment
MUST bundle coturn next to the server with:

- TURN over UDP and TCP on port 3478, and TURN over TLS (TURNS) on port 5349, using the host's
  TLS certificate;
- `use-auth-secret` with a shared secret that only the Harmony server and the TURN server know;
- relaying allowed only to the SFU's addresses and ports. The TURN server MUST NOT relay to
  loopback, private, link-local or other internal addresses (coturn `denied-peer-ip`), except
  the SFU's own address when the SFU has one of them;
- no relaying between two TURN allocations (`no-multicast-peers`, no client-to-client relay).

Clients pass the TURN servers to their ICE agent (`iceServers`) and let ICE choose; they SHOULD
NOT force relay. TURN on port 443 via SNI routing is a later option (§12).

### 5.3 TURN credentials

`GET /ice-servers` (auth **S**, §7) returns short-lived credentials:

```json
{ "ice_servers": [
    { "urls": ["turn:turn.example.org:3478?transport=udp",
               "turn:turn.example.org:3478?transport=tcp",
               "turns:turn.example.org:5349?transport=tcp"],
      "username": "1764727200:2c3f9a1e7b",
      "credential": "<base64 HMAC>" } ],
  "expires_at": 1764727200000 }
```

- `username` is `<expiry as UNIX seconds>:<opaque id>` and `credential` is
  `base64(HMAC-SHA1(shared secret, username))`, the TURN REST convention coturn implements.
- The opaque id MUST NOT reveal the actor: the host uses a random value per issue (it MAY keep
  the mapping to the session for abuse handling).
- Lifetime: 1 hour by default, at most 24 hours. Clients fetch credentials when joining (the join
  response includes them, §2.3) and again before `expires_at` for an ICE restart. A TURN
  allocation made before expiry stays valid for its own lifetime.
- The host rate-limits the endpoint to 10 requests per minute per session.
- The list MAY be empty when the operator disabled TURN; clients then rely on direct UDP and TCP.
