<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-voice specification](../harmony-voice.md).

## 7. HTTP API

All paths are relative to `https://<host>/.p2/harmony-voice/v0`. Conventions, auth classes and
errors are those of [chat §5.1](../chat/05-http-api/01-conventions.md#51-conventions). Channel, community and member ids are those of harmony-chat on
the same host. Additional error code:

| HTTP | `code` | Meaning |
|---|---|---|
| 409 | `GATEWAY_REQUIRED` | The device has no live `harmony-voice` gateway subscription on this host (§2.3). |

| Route | Auth | Body → Response |
|---|---|---|
| `GET /ice-servers` | S | → `{ "ice_servers", "expires_at" }` (§5.3) |
| `GET /channels/{cid}/voice` | S, can view | → `{ "items": [VoiceState] }` the room's participants |
| `POST /channels/{cid}/voice` | S, §2.3 | `{ "self_mute": bool, "self_deaf": bool, "ring"?: bool }` (`ring` only for DMs, §3.2) → `200 { "state": VoiceState, "participants": [VoiceState], "ice_servers", "expires_at", "call": Call? }`. Joins (or rejoins after a move, §2.5). |
| `DELETE /channels/{cid}/voice` | S, participant | → 204. Leaves. |
| `PATCH /channels/{cid}/voice/me` | S, participant | `{ "self_mute"?, "self_deaf"? }` → VoiceState (§2.4) |
| `PATCH /channels/{cid}/voice/{fid}` | S, §2.5 | `{ "server_mute"?, "server_deaf"?, "channel_id"?: ULID? }` → VoiceState, or 204 for a disconnect. Community voice channels only. |
| `PATCH /communities/{id}/members/{fid}/voice` | S, `MUTE_MEMBERS` / `DEAFEN_MEMBERS` in some voice channel of the community | `{ "server_mute"?, "server_deaf"? }` → `{ "server_mute", "server_deaf" }` for a member who is not connected (§2.5) |
| `GET /channels/{cid}/call` | S, DM participant | → Call, or `404` when there is no live call |
| `POST /channels/{cid}/call/ring` | S, connected participant | `{ "fids"?: FID[] }` → Call (§3.2) |
| `POST /channels/{cid}/call/decline` | S, rung participant | → 204 (§3.3) |
| `GET /channels/{cid}/calls` | S, DM participant | `?after&limit` → `{ "items": [Call], "next" }` ended calls, newest first (§3.4) |

Continuity (§9.2): in the availability profile `POST /channels/{cid}/voice` (without ringing),
`DELETE /channels/{cid}/voice`, `PATCH /channels/{cid}/voice/me`, `POST /channels/{cid}/call/decline`
and every `GET` are allowed; everything else answers `CONTINUITY_RESTRICTED`.
