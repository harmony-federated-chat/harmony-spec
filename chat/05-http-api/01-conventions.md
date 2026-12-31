<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

## 5. HTTP API

### 5.1 Conventions

- All paths are relative to `https://<server>/.p2/harmony-chat/v0`.
- Authentication: the session token is sent exactly as for authenticated core routes
  (`Authorization: Bearer <token>`). Auth classes used below:
  - **S**: any session on this server: an HSAT for local actors, an FSAT (core §6.8) for actors
    of other servers. BSATs (core §11.2.1) MUST be rejected with `UNAUTHORIZED`.
  - **Own**: only the actor whose provider is this server (in profile v0.1: an HSAT).
  - **None**: no authentication.
- Every request authenticated with **S** identifies a device `(fid, session_id)`.
- Successful creations return `201` with the object, updates `200` with the object, deletions
  and actions without a body `204`.
- Lists use cursor pagination: query `limit` (default 50, maximum 100) and `after` (opaque
  cursor or id); response `{ "items": [...], "next": string? }`. Message lists are the exception
  (§5.9.1).
- Responses may be zstd- or gzip-compressed per `Accept-Encoding`.
- Rate-limited requests get `429` with `Retry-After` (seconds).

Error body for every `4xx`/`5xx`:

```json
{ "error": { "code": "MISSING_PERMISSION", "message": "human-readable text",
             "details": { "permission": "MANAGE_CHANNELS" } } }
```

| HTTP | `code` | Meaning |
|---|---|---|
| 400 | `VALIDATION_FAILED` | Malformed JSON, field out of range. `details.field` names the field. |
| 400 | `SIGNATURE_INVALID` | Outer signature or credential does not verify. |
| 400 | `INVALID_COMMIT` | MLS message fails validation (§4.4.4). |
| 400 | `LIMIT_REACHED` | A count limit (§7) would be exceeded. `details.limit` names it. |
| 401 | `UNAUTHORIZED` | Missing, invalid or wrong-class token. |
| 403 | `MISSING_PERMISSION` | `details.permission` names the bit. |
| 403 | `COMMUNITY_CREATION_RESTRICTED` | The host's creation policy (§3.1) does not allow this actor to create communities. |
| 403 | `MOVE_NOT_PROVEN` | No move statement of the old account that the host takes (§8.4). |
| 403 | `BANNED` | Actor is banned from the community. |
| 403 | `ROLE_HIERARCHY` | Target role or member is not below the caller. |
| 404 | `NOT_FOUND` | Unknown object, or not visible to the caller. |
| 409 | `STALE_EPOCH` | Envelope epoch is not the group's current epoch. `details.current_epoch`. |
| 409 | `GROUP_PENDING` | Channel has no MLS group yet (§4.3.4). |
| 409 | `COMMIT_CONFLICT` | Commit not for the current epoch. `details.current_epoch`. |
| 409 | `NOT_ENTITLED` | Device is not in `D(g)` (or not in `R(g)`) for the group. |
| 409 | `ALREADY_EXISTS` | Object exists and cannot be created twice. |
| 409 | `STALE_APPROVALS` | A revocation does not keep an earlier one: fetch the device statements again (§5.10.7). |
| 409 | `STALE_PROFILE` | (v0.2) The signed profile's version is not higher than the last one (§2.11.7). |
| 409 | `VAULT_REPLACED` | The key backup named by the request is not the current one (§5.14). |
| 410 | `INVITE_INVALID` | Invite expired, used up or revoked. |
| 413 | `PAYLOAD_TOO_LARGE` | |
| 413 | `QUOTA_EXCEEDED` | (v0.2) The actor's attachment storage on this host is full (§5.11.1). `details`: `used`, `limit`, `needed` (bytes). |
| 503 | `CONTINUITY_RESTRICTED` | The session is in continuity mode (core §11): its actor's home server cannot be reached, and its profile does not allow this request (see §9.3). |
| 422 | `CERT_UNVERIFIABLE` | Author's ID-Cert or its status cannot be established now (not `currentVerified`). Clients retry with backoff. |
| 429 | `RATE_LIMITED` | |
| 429 | `SLOWMODE` | (v0.2) The channel's slow mode (§2.13). `details.retry_after`: seconds to wait. Has `Retry-After`. |
| 403 | `MEMBER_TIMED_OUT` | (v0.2) The member is timed out (§2.14). `details.until`: end of the timeout. |
| 403 | `AUTOMOD_BLOCKED` | (v0.2) A host auto-moderation rule refused the message (§2.15a). `details.rule`. |
| 501 | `UNSUPPORTED` | Feature reserved or deferred (e.g. voice channels on a host without harmony-voice). |
