<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.6 DMs (host)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /dms` | Own | `{ "recipients": FID[] }` (1 for `dm`, 1–9 for `group_dm`), `"name"?` → Channel |
| `GET /dms` | S | `?with=<FID>` optional filter → `{ "items": [Channel] }` DMs on this host that include the caller |
| `PATCH /dms/{cid}` | S, `group_dm` owner | `{ "name"?, "icon"? }` → Channel |
| `PUT /dms/{cid}/recipients/{fid}` | S, `group_dm` participant | → Channel. Adds a participant. |
| `DELETE /dms/{cid}/recipients/{fid}` | S, owner, or self | → 204. Self = leave. A `dm` cannot be left, only hidden client-side. |
| `PUT /dms/{cid}/recipients/@me/persona` | S, participant | PersonaCert with scope `dm:<cid>` (§2.11.5) → Channel. Same checks as §5.4. Emits `dm.update`. |
| `DELETE /dms/{cid}/recipients/@me/persona` | S, participant | → Channel without the caller's persona |

`POST /dms` is limited to the caller's own provider, so a DM is always hosted by its creator's
provider (§3.1). The host rejects a second `dm` between the same two actors on the same host
by returning the existing one with `200`.

**v0.2: requests.** `POST /dms` creates the DM with the creator as the only accepted
participant (§3.3.1); a recipient that is local to the host and whose provider rules (§3.3.1)
say "skip" is accepted at once, and the DM starts as before. The Channel gains `request` (the
caller is a pending participant) and `pending_recipients` (FID[], participants who have not
accepted).

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /dms/{cid}/accept` | S, pending participant | → Channel. Accepts; idempotent for an accepted participant. |
| `GET /me/dm-settings` | Own | → `{ "dm_from": "nobody" \| "community" \| "anyone", "communities": { "<community_id>": bool } }` |
| `PUT /me/dm-settings` | Own | `{ "dm_from"? }` → same |
| `PUT /me/dm-settings/communities/{id}` | Own | `{ "allow": bool \| null }` → same (`null` removes the explicit value) |

The host rejects a second message by the creator into a channel whose participants are all
pending with `409 DM_REQUEST_PENDING`. It records no read state, typing or presence for a
pending participant.


Blocking: `PUT /me/blocks/{fid}`, `DELETE /me/blocks/{fid}`, `GET /me/blocks` (Own, on the
provider; the list is plaintext there). The provider drops inbox items from blocked actors
(§5.13), and the blocker's clients hide DMs and messages from blocked actors. v0.1 does not
let hosts enforce blocks.
