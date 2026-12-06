<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.4 Members and bans (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /communities/{id}/members` | S, member | `?after=<FID>&limit` → `{ "items": [Member], "next" }`, sorted by FID |
| `GET /communities/{id}/members/{fid}` | S, member | → Member |
| `PATCH /communities/{id}/members/{fid}` | S, see notes | `{ "nick"?: string?, "roles"?: ULID[] }` → Member. `nick` needs `CHANGE_NICKNAME` (self) or `MANAGE_NICKNAMES`; `roles` needs `MANAGE_ROLES` and hierarchy. |
| `DELETE /communities/{id}/members/{fid}` | S, `KICK_MEMBERS` | `?reason=` (v0.2, for the audit log) → 204 (kick) |
| `DELETE /communities/{id}/members/@me` | S, member (not owner) | → 204 (leave) |
| `PUT /communities/{id}/members/@me/persona` | S, member | PersonaCert (§2.6) → Member. The host checks `fid` is the caller, `scope` is `chat:<id>`, `issued_at` is at most 5 minutes in the future, `expires_at` is in the future and at most 30 days after `issued_at` (§2.11.4), and the signature against the certificate named in the statement (like an envelope signature, §4.8.1): `SIGNATURE_INVALID`, `CERT_UNVERIFIABLE`, `VALIDATION_FAILED`. Emits `member.update`. |
| `DELETE /communities/{id}/members/@me/persona` | S, member | → Member with `persona: null` |
| `PUT /communities/{id}/members/{fid}/timeout` | S, `KICK_MEMBERS` + hierarchy | (v0.2) `{ "until": ts, "reason"?: string }` (at most 28 days from now) → `{ "community_id", "fid", "until" }`. Emits `member.timeout`. |
| `DELETE /communities/{id}/members/{fid}/timeout` | S, `KICK_MEMBERS` + hierarchy | (v0.2) → 204. |
| `GET /communities/{id}/timeouts` | S, `KICK_MEMBERS` | (v0.2) → `{ "items": [ { "fid", "until", "set_by", "reason" } ] }` the active timeouts. |
| `GET /communities/{id}/bans` | S, `BAN_MEMBERS` | → `{ "items": [Ban], "next" }` |
| `PUT /communities/{id}/bans/{fid}` | S, `BAN_MEMBERS` | `{ "reason"?: string?, "delete_messages_seconds"?: number }` (0–604800) → Ban |
| `DELETE /communities/{id}/bans/{fid}` | S, `BAN_MEMBERS` | `?reason=` (v0.2) → 204 |
