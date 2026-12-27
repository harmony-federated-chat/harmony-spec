<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.2 Space list and profile (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /actors/{fid}/profile` | None | → Profile (§2.8). 404 if `fid` is not provided for here. |
| `PATCH /me/profile` | Own | `{ "display_name"?: string?, "avatar"?: ULID?, "bio"?: string?, "banner"?: ULID? }` → Profile (`bio` and `banner`: v0.2, §2.11.1). A change drops `signed` (§2.11.7) |
| `PUT /me/profile` (v0.2) | Own | SignedProfile (§2.11.7) → Profile. `VALIDATION_FAILED`, `SIGNATURE_INVALID`, `CERT_UNVERIFIABLE`, `STALE_PROFILE`. Emits `profile.update`. A client that gets 404 or 405 from an older provider uses `PATCH` |
| `GET /me/spaces` | Own | → `{ "items": [Space] }` (no pagination; ≤ 1000) |
| `PUT /me/spaces/{key}` | Own | Space → Space |
| `DELETE /me/spaces/{key}` | Own | → 204 |

Space: `{ "key": string, "host": string, "kind": "community" | "dm" | "folder", "id": ULID, "position": number, "name"?: string, "color"?: string, "folder"?: ULID }`.
`key` is `<host>/<id>`. Clients add a space when they join or create one and remove it when they
leave; the list tells new devices which hosts to connect to (§4.5). It is plaintext metadata
on the provider.

Folders group communities in a client's server list. A folder is a space of kind `folder`
with `key` `folder/<id>` and an empty `host`. `name` (at most 32 characters) and `color`
(`#rrggbb`, lower case) are optional and only allowed on folders. A community space names its
folder in `folder`, the `id` of a folder space of the same actor; the server rejects an unknown
folder with `VALIDATION_FAILED`. Folders cannot be nested, and `dm` spaces are never in one.
`position` orders the folders and the communities outside folders among each other, and
orders the communities inside a folder among themselves. An actor has at most 50 folders
(`LIMIT_REACHED`, `limit: "folders"`). `PUT` replaces the whole space, so a community put
without `folder` leaves its folder. Deleting a folder dissolves it: its communities stay in
the list at the top level. Every change to the list is pushed to the actor's devices as
`spaces.update` (§6.3.4).

**v0.2: pinned channels.** A community space may carry `pinned`: an array of at most 100
different channel IDs (ULIDs) in the order the actor wants them at the top of that community's
channel list. It is absent when empty, and not allowed on `dm` and `folder` spaces. The server
does not check that the channels exist: clients drop unknown ones. Like the rest of the space
list it is plaintext metadata on the provider, and a change is pushed as `spaces.update`.
Because `PUT` replaces the whole space, a client that changes a community space keeps the
`pinned` it read.

**v0.2: DM request key** (§4.3.8):

| Method, path | Auth | Request → Response |
|---|---|---|
| `PUT /me/request-key` | Own | `{ "statement": RequestKeyStatement, "replaces"?: ULID }` → 204; `ALREADY_EXISTS` if another key is published and `replaces` does not name it (§4.3.8) |
| `GET /actors/{fid}/request-key` | none | → `{ "statement": RequestKeyStatement }`, or `NOT_FOUND` if none is published |
