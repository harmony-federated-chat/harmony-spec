<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.13 Inbox (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `POST /inbox/{fid}` | S | `{ "kind": "dm", "host": string, "channel_id": ULID }` → 202 |
| `GET /inbox` | Own | → `{ "items": [ { "id", "from": FID, "kind", "host", "channel_id", "created_at" } ], "next" }` |
| `DELETE /inbox/{id}` | Own | → 204 |

The provider drops items from actors the recipient blocked and rate-limits per sender (§7). The
recipient's client checks the item by fetching `GET /dms` on the named host (with an FSAT) and
then adds the DM to its space list. Inbox items carry no message content (v0.2: except the sealed
first message of a request, §4.3.8).
`host` is a domain with an optional port, at most 253 characters; the provider refuses anything
else and clients ignore such an item.

**v0.2: requests.** `POST /inbox/{fid}` also takes `{ "kind": "dm.request", "host",
"channel_id", "channel_type": "dm" | "group_dm", "request"?: { "key_id", "kem_output": b64u,
"ciphertext": b64u } }` (sealed to the DM request key, §4.3.8; at most 16 KiB). The provider
applies the rules of §3.3.1 and stores the item as `dm` (skips the list) or `dm.request`,
whichever kind the sender posted; it always answers `202` with an empty body. Items:

`{ "id", "from", "kind": "dm" | "dm.request", "host", "channel_id", "channel_type", "created_at",
"ignored": bool, "request"?: {...}, "from_profile"?: { "display_name", "avatar" } }`

`from_profile` is set only for senders of this server, and not for one who presents a persona in
that DM when the DM is on this server. A client shows the name sealed in the request over it. For `dm.request` the provider also
limits (§7): requests per sender actor, per sending server (other servers), and the pending
items per recipient (further ones are dropped silently like blocked ones).

| Method, path | Auth | Request → Response |
|---|---|---|
| `PATCH /inbox/{id}` | Own | `{ "ignored": bool }` → 204 |
| `POST /inbox/{id}/accept` | Own | → 204. Records consent for the sender, deletes the item. |
| `POST /inbox/{id}/report` | Own | `{ "note"?: string }` → 204. Stores the item and its sealed payload, opened by the recipient and re-sealed to nobody: the report holds the signed payload (§4.3.8) and the sender's ID-Cert so that the operator can verify it (§4.11). |
