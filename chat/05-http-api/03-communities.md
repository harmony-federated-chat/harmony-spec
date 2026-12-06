<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.3 Communities (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /communities` | S | `{ "name": string, "icon"?: ULID }` → `{ "community": Community, "channels": Channel[], "roles": Role[] }` (defaults per §2.2) |
| `GET /communities` | S | → `{ "items": [Community] }` communities the caller is a member of on this host |
| `GET /communities/{id}` | S, member | → `{ "community", "channels", "roles", "me": Member }`; `channels` only those the caller can view (plus categories containing them) |
| `PATCH /communities/{id}` | S, `MANAGE_COMMUNITY` | `{ "name"?, "description"?, "icon"?, "banner"? }` → Community |
| `DELETE /communities/{id}` | S, owner | → 204. Deletes everything. |
| `POST /communities/{id}/owner` | S, owner | `{ "fid": FID }` → Community |

Hosts apply their creation policy (§3.1) here. An actor it does not allow, local or foreign, gets
`COMMUNITY_CREATION_RESTRICTED`. Foreign actors the policy admits create with an FSAT (§3.2) and
become the owner.

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /server` | none | → `{ "community_creation": { "local": "everyone" \| "admins", "foreign": "nobody" \| "allowlist" \| "everyone", "foreign_allow": [string] } }` |
