<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md). Continues
[§8 Migration](08-migration.md).

> **Draft (H9, 2026-12-13).** Not yet decided. The open questions are listed in §8.13; the text
> below assumes the recommended answers.

### 8.5 Portable history: principles

History moves between servers in three ways: a whole community moves to another host (§8.7), an
actor takes the conversations they could read to their new provider as a personal archive
(§8.9), and history from other chat apps is imported (§8.11). All three rest on the same rules:

1. **Envelopes are host-independent.** Neither signature names the host (§4.8.1, §4.8.2), and the
   ciphertext's AAD names only the channel (§4.7). An envelope copied to another server
   therefore verifies there as it did on its first host, as long as its `channel_id` is kept.
2. **Moved envelopes are byte-identical.** Every server and client that moves history MUST keep
   `id`, `channel_id`, `kind`, `target_id`, `author`, `session_id`, `cert_serial`, `group_id`,
   `epoch`, `nonce`, `ciphertext`, `client_ref`, `client_ts`, `attachment_ids`, `mention_hints`,
   `reaction_tag`, `signature` and `created_at` unchanged, and keep `resigned_from` (§8.2) where
   present.
3. **Nobody signs for another author.** Moving history never re-signs an envelope. Only its
   author may change its outer signature, by the re-signing of §8.2 (core §12.3). Imported
   history from other apps is signed by the importer and marked as imported (§8.11); it is never
   presented as written by an FID.
4. **No re-encryption.** Content keeps its `(group_id, epoch)` history key (§4.6). Readers
   decrypt moved history with the keys they already hold in their local store or vault, or
   request them (§4.6.4). Inner signatures are not changed: re-signing or re-encrypting the inner
   payload is not needed for any flow in this chapter (it stays deferred, §9.2).
5. **Verification on arrival.** A server that receives moved history MUST verify every outer
   signature (core §9.5.1) against the ID-Certs bundled with it (§8.6) or fetched from the
   author's home server, and MUST reject envelopes whose state is `rejected`. Unlike new
   envelopes (§4.8.1), moved envelopes are accepted as `currentVerified`, `historicallyVerified`
   or `revoked` (shown only if created before the revocation, §4.8.3): their signing time lies in
   the past, and the author's certificate may have expired since.
6. **Completeness is checked, not trusted.** Signatures prevent forgery, not omission. Every
   moved set of envelopes carries a per-channel digest (§8.6.2) signed by whoever vouches for it
   (the community owner, or the archiving actor); receivers compare it.

### 8.6 History archive format

Community archives (§8.7) and personal archives (§8.9) share one format: a gzipped tarball
(core §12.7 style) named `<kind>-<20 random digits>.harmony.tar.gz`, `kind` being `community`
or `personal`, containing:

| Path | Content |
|---|---|
| `manifest.json` | §8.6.1, signed. |
| `structure.json` | Community archives only: §8.7.2. |
| `channels/<channel_id>.p2mb` | The channel's envelopes as message batches (§8.3), oldest first, in batches of at most 1000. Each message object also carries `created_at`, `verification` (the state its host last supplied), `thread_id` and `resigned_from` where present. Edits and reactions are envelopes of their own (`kind`). |
| `attachments/<attachment_id>` | Encrypted attachment blobs, as stored by the host (§5.11). |
| `certs/<fid>/<cert_serial>.pem` | Every ID-Cert that signed an envelope in the archive, plus the cache validity information (core §9.7) the archiving client last obtained for it, in `<cert_serial>.validity.json`. |
| `keys.json` | Personal archives only, optional: §8.9.3. |

#### 8.6.1 Manifest

```json
{
  "context": "harmony-chat.v0.archive",
  "kind": "community",
  "created_at": 1764720000000,
  "signer": { "fid": "owner@example.org", "session_id": "a1b2c3", "cert_serial": "1234" },
  "origin_host": "chat.example.org",
  "community_id": "01JE7R2V...",
  "channels": [
    { "channel_id": "01JE7R5C...", "origin_host": "chat.example.org", "count": 18234,
      "first_id": "01JE...", "last_id": "01JF...", "digest": "<b64u>", "complete": true }
  ],
  "attachments": { "count": 412, "bytes": 1873200000, "digest": "<b64u>" },
  "move": null
}
```

`signature` (a sibling of the manifest in `manifest.json`: `{ "manifest": {...}, "signature":
"<b64u>" }`) is a hybrid signature (§4.2.6) by the signer's session over the JCS of `manifest`.
`community_id` is `null` and `kind` is `personal` for personal archives. `complete` is `false`
when the archiving device could not read every envelope of the channel (for example a keeper
without access to a private channel, §8.8); receivers MUST show such a channel's history as
partial. `move` is set for community moves (§8.7.3).

#### 8.6.2 Digests

The channel digest chains the envelopes in `id` order:

```
d_0 = SHA-256("harmony-chat.v0 archive-channel" || 0x00 || ASCII(channel_id))
d_i = SHA-256(d_{i-1} || ASCII(id_i) || SHA-256(signature_i bytes))
digest = d_n
```

The attachment digest is the same chain over attachment ids in byte order with the SHA-256 of
each blob instead of the signature. A receiver MUST recompute both and reject an archive whose
digests or counts differ from the manifest. A client that holds the same channel in its local
store MAY compare the chain with its own copy and SHOULD report a mismatch to the user ("the new
host's copy of #channel differs from yours").

### 8.7 Moving a community

#### 8.7.1 Overview

The owner moves a community, with its channels, members, roles and full history, from its host
("old host") to another harmony-chat host ("new host"). Community, channel, role and message ids
stay the same, so every envelope keeps verifying (§8.5) and no member has to re-sign anything.
MLS groups are not moved: the new host binds new groups to itself (§4.2.3), and members' devices
join them through the usual group creation and reconciliation (§4.3.4, §4.4).

Only the owner may move a community (Q-H9-2). The move is a sensitive action: the old host MUST
require the core §6.6 confirmation for `POST /communities/{id}/move`.

#### 8.7.2 Structure

`structure.json` is the host-visible state of the community at the time the archive was made:
the community object (§2.2), roles (§2.3), channels with overwrites (§2.4), members with their
role assignments, nicknames and `joined_at` (§2.6), bans, invites (codes are re-issued, §8.7.4),
custom emoji and stickers with their public images (§2.16), pins (§2.17), threads and forum posts
(§2.18), slow-mode settings (§2.13), host auto-moderation rules (§2.15a), the encrypted content
rules (§2.15b), and the audit log (§2.12). It never contains tokens, webhook secrets, push
subscriptions, read states or MLS state. Read states move with each member's next read (clients
re-send their positions after the move). Webhooks are re-created with new secrets by their owners.

#### 8.7.3 Procedure

1. **Reserve.** The owner's client checks the new host's creation policy (§3.1), obtains an FSAT
   there, and calls `POST /migration/communities` with `{ "community_id" }`. The new host checks
   that no community, channel or role with the archive's ids exists (else `ALREADY_EXISTS`) and
   returns `{ "reservation_id", "expires_at" }` (7 days).
2. **Freeze.** The owner calls `POST /communities/{id}/move` on the old host with
   `{ "to_host", "reservation_id" }`. The old host sets the community to `moving`: reads keep
   working, and every write (messages, edits, reactions, structure, joins) fails with
   `409 COMMUNITY_MOVING`. It emits `community.move` (§8.10.1) with `state: "moving"`. Clients
   show "This community is moving to <host>; it is read-only until the move ends." The owner can
   abort with `DELETE /communities/{id}/move` until step 5.
3. **Export.** The owner's client (or a keeper device of the owner, §4.6.6, which suits large
   communities) downloads `GET /communities/{id}/archive` from the old host: a community archive
   (§8.6) without manifest, which the client completes. The old host MUST include every envelope
   it stores for the community, including `degradedContinuity` ones, which it marks with their
   resolution record (core §11.4: cert serial and send timestamp) (Q-H9-4). The client verifies
   every outer signature, computes the digests, and signs the manifest with `move`:

   ```json
   "move": { "from_host": "chat.example.org", "to_host": "new.example.net",
             "reservation_id": "01JE...", "community_id": "01JE7R2V...",
             "owner": "owner@example.org", "moved_at": 1764720000000 }
   ```

   The signed manifest is the **move notice**: anyone can check that the community's owner moved
   it, where to, and what history it carried.
4. **Import.** The client uploads the archive to the new host in parts
   (`PUT /migration/communities/{reservation_id}/archive/{part}`, resumable, each part at most
   64 MiB) and calls `POST /migration/communities/{reservation_id}/commit`. The new host MUST:
   check the manifest signature and that its signer is `structure.json`'s owner and the caller;
   verify every envelope (§8.5 rule 5) and the digests; take over every resolution record and
   resolve it by core §11.4 itself; restore the structure; mark all channels' `group_id` `null`
   (§4.3.4) while keeping each channel's history epochs for `GET /channels/{cid}/key-epochs`; and
   store the move notice. It answers with a receipt `{ "community_id", "host", "accepted_at" }`.
5. **Switch.** The client calls `POST /communities/{id}/move/complete` on the old host with the
   signed manifest. The old host checks the manifest's signature and `move` fields, then sets the
   community to `moved` (§8.7.5) and emits `community.move` with `state: "moved"` and the notice.
6. **Rejoin.** Each member's client that receives the event (or later meets `410 COMMUNITY_MOVED`)
   verifies the move notice (§8.7.6), replaces the space list entry's `host` (§5.2), obtains an
   FSAT on the new host, and connects. The new host leases group creation (§4.3.4) to the first
   online device of each scope and reconciles the rest. Members who are offline for months follow
   the redirect when they next connect.

The new host serves the moved history with the history rule of §3.4 unchanged (`joined_at`
moves with the member). Clients request missing history keys as usual (§4.6.4); shares travel in
the new groups.

#### 8.7.4 What moves and what changes

| Item | After the move |
|---|---|
| Community, channel, role, category, thread, message and attachment ids | Unchanged. |
| Envelopes, signatures, ciphertext, history keys | Unchanged (§8.5). |
| Members, roles, nicknames, `joined_at`, bans | Unchanged, keyed by FID. |
| Owner | Unchanged. |
| MLS groups | New groups on the new host; old `group_id`s remain only as key labels on old envelopes. |
| Invites | Re-issued on the new host with the same settings; old invite URLs are redirected by the old host (§8.7.5). |
| Webhooks, bot command registrations | Re-created by their owners (secrets never leave the old host). Bot memberships move like any member. |
| Read states, push subscriptions, notification settings | Re-sent by clients to the new host. |
| Audit log | Moved, plus one entry `community.move` on the new host. |
| Custom-emoji and sticker images, community icon and banner | Moved with the archive (public images, §5.12). |

#### 8.7.5 The old host after a move

A host whose community is `moved` MUST:

- answer every route under `/communities/{id}`, `/channels/{cid}` of its channels, and invite
  previews of its invites, with `410 COMMUNITY_MOVED`, `details: { "host", "community_id" }`;
- serve the move notice at `GET /communities/{id}/move` without authentication;
- keep the redirect for at least 365 days (Q-H9-3);
- stop serving content to anyone, and delete envelopes and attachments of the community after 30
  days (Q-H9-3). Until then the owner MAY abort the move only by moving it back.

#### 8.7.6 Verifying a move notice

A client MUST follow a move only if the notice's signature verifies, its signer is the
community's owner as the client last knew it from the old host, `move.community_id` is the
community, and `move.from_host` is the host the client has it on. Then:

- If the notice came from the old host (event or `410`), the client follows automatically and
  shows a one-line system entry: "Moved to <new host> by <owner>".
- If the notice came only from the owner (an inbox item, §8.8.2, while the old host is gone), the
  client asks: "<owner> moved <community> to <new host>. The old host did not confirm it. Follow?"
  This guards against a stolen owner session moving a community unnoticed.

A notice that fails the checks is ignored and logged; the client keeps the old entry.

#### 8.7.7 Moving back, and chains

A community may move again; the new host records the previous notices, and clients follow a
chain of notices one hop at a time. Moving to a host that already has a `moved` tombstone for
the community replaces the tombstone.

### 8.8 When a host disappears or blocks access

#### 8.8.1 Community mirrors

A keeper (§4.6.6) MAY keep a **mirror**: it stores every envelope, attachment and structure
change it can read, and can produce a community archive (§8.6) without the host. Mirroring is a
per-keeper setting (`PUT /me/devices/{session_id}`, `mirror: [community_id]`); the owner's keeper
mirrors their communities by default (Q-H9-5). A mirror of a keeper without access to every
channel is partial (`complete: false`).

#### 8.8.2 Moving without the old host

If the old host is gone, refuses the move, or banned the owner, the owner moves the community from
a mirror: steps 1, 3 (from the mirror) and 4 of §8.7.3, with `move.from_host` naming the lost
host. The new host accepts the import without step 5. The owner's client then posts an inbox item
`{ "kind": "community.moved", "host": <new host>, "community_id", "notice": <signed manifest> }`
(§5.13) to each member's provider; members' clients verify it and ask (§8.7.6). Members without
a provider item learn of the move when the old host comes back (it MUST honour a later
`move/complete`) or not at all.

If the owner is gone too, no one can move the community: an admin can create a new community and
import the mirror as an archived history segment (§8.9.2) of the new channels. This is a fork,
not a move: clients show it as "history restored from <old host> by <admin>".

#### 8.8.3 Personal history

Every client keeps the envelopes it has loaded in its local store (§4.6.2 keeps their keys).
Building a personal archive (§8.9) MUST work from the local store alone when a host is
unreachable or has banned the actor; envelopes the client never loaded are then missing and the
manifest marks those channels `complete: false`. Clients SHOULD keep the envelopes of DMs and
group DMs in full (not only loaded pages), so that a DM survives its host. A banned member can
still archive what their client already holds; the host serves nothing more.

If the actor's own provider (home server) disappears, the vault goes with it; the local store
still has the keys, and a personal archive built from it keeps them (§8.9.3). Identity migration
(core §12.2) is then impossible, because the redirect needs the old home server, so own messages
in the archive stay shown under the old FID.

### 8.9 Personal archive

#### 8.9.1 What it holds

A personal archive holds, for the archiving actor: all DMs and group DMs they take part in, in
full (every participant's envelopes); and the community channels they can read, by their choice
per community (Q-H9-1). It is private: only the actor reads it on the new provider. It does not
publish anything into the conversations it came from; those stay on their hosts.

#### 8.9.2 Building and importing

1. The client builds the archive from the hosts (normal message routes, with its FSATs) and its
   local store, verifies every envelope, and signs the manifest with its current session.
2. On the new provider it uploads the archive with `POST /archive/segments` (manifest) and
   `PUT /archive/segments/{id}/parts/{part}`, then `POST /archive/segments/{id}/commit`. The
   provider verifies per §8.5 rule 5 and the digests, and stores each channel as an **archived
   segment** `{ "segment_id", "origin_host", "origin_channel_id", "kind": "dm" | "group_dm" |
   "channel" | "imported", "name", "count", "first_ts", "last_ts" }`.
3. `GET /archive/segments` lists segments; `GET /archive/segments/{id}/messages?before&limit`
   pages envelopes; `GET /archive/attachments/{id}` serves blobs. Only the owning actor's sessions
   may call them. Archive storage counts against a per-actor archive quota (§7).

Clients show archived segments read-only, in an "Archive" section, and as earlier history above
a live DM with the same participants (by FID, following confirmed redirects, core §12.2.1).

#### 8.9.3 Keys

`keys.json` carries the history keys (§4.6.2) needed for the archive's envelopes, encrypted like a
vault record under an archive key `AK`, with `AK` wrapped by the vault key (`kind: "vault"`) and
optionally by an export code (`kind: "code"`, 25 Crockford base32 characters, wrapped as the
recovery wrapper of §4.9.2 with `info = "archive"`). On import the client adds the keys to the
new vault. An archive with an export code stays readable without any vault, for example when the
old provider is gone.

#### 8.9.4 Verification and attribution

Archived envelopes are verified as moved envelopes (§8.5 rule 5), using the bundled certs and
validity information when the authors' home servers cannot be reached; most show as
`historicallyVerified`. The envelope's own `channel_id` is checked against the segment's
`origin_channel_id` in place of the current channel (§4.8.2).

Own messages are not re-signed on import. If the archive's signer has a confirmed redirect (core
§12.2.1) to the importing actor, the client shows the signer's messages under the importing actor,
with "sent as <old FID>" on hover. Core §12.5 step 3 describes re-signing data before import;
re-signing is optional (core §12.2), and an archive holds other authors' messages that only their
authors could re-sign, so this chapter keeps original signatures (conformant; noted for the core
authors, §8.13 note).

The core §12.7 export keeps its own `messages.p2mb` (§8.1); a personal archive is placed in the
same tarball under `harmony-chat/personal.harmony.tar.gz` when the user exports everything.

### 8.10 Events and errors

#### 8.10.1 Gateway

| Event | Payload | To |
|---|---|---|
| `community.move` | `{ "community_id", "state": "moving" \| "moved" \| "aborted", "to_host", "notice"? }` | All members connected to the old host. |
| `archive.update` | `{ "segment_id", "state": "importing" \| "ready" \| "failed", "error"? }` | The actor's sessions on the provider. |

#### 8.10.2 Errors

| Status | Code | Meaning |
|---|---|---|
| 409 | `COMMUNITY_MOVING` | The community is read-only during a move (§8.7.3). `details.to_host`. |
| 410 | `COMMUNITY_MOVED` | The community lives elsewhere. `details`: `host`, `community_id`. |
| 400 | `ARCHIVE_INVALID` | A signature, digest, count or id check of §8.5–§8.6 failed. `details`: `reason`, `channel_id`?, `id`?. |

### 8.11 Importing history from other apps

#### 8.11.1 Model

An importer turns another app's export into Harmony messages that are **signed by the importing
actor and marked as imported**. They never carry another app user's identity as an FID, and
clients never show them as written by a Harmony member. Converters run in the client (desktop,
CLI) and never upload the source file to any server.

An import goes either into a community (an admin imports a channel's history, for example when
moving a community from Discord) or into the importer's personal archive (their own DMs and
group chats from another app).

#### 8.11.2 Generic import schema

Converters produce one JSON document per source export:

```json
{
  "context": "harmony-import.v1",
  "source": { "app": "discord", "format": "discordchatexporter-json", "tool": "DCE 2.43",
              "exported_at": 1764720000000, "sha256": "<b64u of the source file(s)>" },
  "participants": [ { "ref": "p1", "source_id": "80351110224678912", "name": "mira",
                      "display_name": "Mira", "bot": false } ],
  "conversations": [ { "ref": "c1", "kind": "channel", "source_id": "1234", "name": "general",
                       "topic": null, "parent": null } ],
  "messages": [ {
    "conversation": "c1", "source_id": "5678", "author": "p1", "ts": 1700000000000,
    "edited_ts": null, "text": "Harmony markdown (§2.9.6)", "reply_to": null,
    "attachments": [ { "path": "media/abc.png", "name": "abc.png", "mime": "image/png",
                       "size": 1234 } ],
    "reactions": [ { "emoji": "👍", "count": 3 } ], "pinned": false,
    "system": null
  } ]
}
```

`kind` is `channel`, `thread`, `dm` or `group_dm`; `parent` names a channel for threads. `system`
holds a source system event (`join`, `pin`, `call`, ...) shown as a plain line. Unknown source
features are dropped; converters SHOULD report what they dropped.

#### 8.11.3 Imported messages

Each source message becomes one envelope `kind: "message"` by the importer's device, whose
content body (§2.9.2) carries:

```json
"imported": { "import_id": "01JE...", "app": "discord", "source_id": "5678",
              "conversation": "1234", "author": { "source_id": "80351110224678912",
              "name": "mira", "display_name": "Mira" }, "ts": 1700000000000,
              "edited_ts": null, "reply_to": "5677" }
```

- The importer posts them with `?import_id=<id>` on the send route; `import_id` is host-visible
  routing data like `thread_id` (not covered by the outer signature). The inner `imported` block is
  what clients trust.
- `mention_hints` MUST be `null`; hosts MUST NOT count unread mentions, send pushes or bump
  unread counts for envelopes with an `import_id`. Imports do not ping anyone.
- Reactions are part of the `imported` body as counts (`"reactions"`), not reaction envelopes.
  Replies point to `source_id`s within the import.
- Attachments are re-uploaded encrypted (§2.9.4) by the importer.
- Imports into a community require `MANAGE_CHANNELS` in the target channel; the host exempts
  import envelopes from slow mode and the per-actor message rate limit and applies an import
  rate limit instead (§7). An import is started with `POST /channels/{cid}/imports`
  (`{ "app", "count", "source_sha256" }` → `{ "import_id" }`) and ended with
  `POST /channels/{cid}/imports/{import_id}/done`. Imports go into channels that have no live
  messages yet, so imported history comes before live history in id order.
- Imports into the personal archive use an archived segment of kind `imported`, encrypted with
  the personal group's history keys (§4.3.7).

Clients render an imported message under the source author's display name, with a neutral avatar
and the mark "Imported from <app>", show `ts` as its time, and show "imported by <importer> on
<date>" on hover. They MUST NOT link the source name to a Harmony profile, even when names match
(Q-H9-6).

#### 8.11.4 What can be verified

| Claim | Verifiable? |
|---|---|
| The importer posted this content, unchanged since | Yes: both signatures, like any message. |
| When it was imported | Yes, to within 5 minutes (`client_ts`, `created_at`). |
| It came from a given source export | Only against the source file: `source_sha256` is signed in the import start, so anyone holding the file can re-run the converter and compare. |
| Who wrote it in the other app, and when | No. The source apps sign nothing a Harmony client can check. Clients say so ("Imported; original author not verified"). |

#### 8.11.5 Sources

| Source | Gives | Notes |
|---|---|---|
| DiscordChatExporter JSON (`--format Json`, with `--media`) | Whole channels and threads, all authors, attachments, reactions, replies | First target for community moves (Q-H9-7). Exporting with a bot token of the community's own bot is within Discord's terms; a user token is not, and the importer says so. |
| Discord data package (`messages/c<id>/messages.json`, or `.csv` in older packages) | Only the requester's own messages, per channel and DM, no other authors | First target for personal imports. |
| Telegram Desktop export (`result.json`) | Chats and groups with all authors, media if selected | Second wave. |
| Slack workspace export (per-channel daily JSON) | Public channels on free plans; private channels and DMs only on Business+ and Enterprise exports | Second wave. |
| Matrix (Element "Export chat", JSON) | One room at a time, as decrypted by the exporting client | Second wave; no standard whole-account export exists. |
| WhatsApp chat export (`.txt`, localised date formats) | One chat, no ids | Later; parsing is locale-dependent. |

### 8.12 Conformance

Ids: `MS-n` server, `MC-n` client, `MI-n` importer (converters and import flow). Implementations
name the id in the test that covers it.

| Id | Setup and action | Expected |
|---|---|---|
| MS-1 | Non-owner calls `POST /communities/{id}/move`. | `403 MISSING_PERMISSION`. |
| MS-2 | Owner moves; a member sends a message during `moving`. | `409 COMMUNITY_MOVING`, `details.to_host`. |
| MS-3 | `GET /communities/{id}/archive` on a community with 3 channels, edits, reactions, threads, attachments and a `degradedContinuity` message. | Every envelope present, byte-identical to what `GET /channels/{cid}/messages` serves; the degraded one carries its resolution record. |
| MS-4 | Commit an archive whose manifest is signed by a member who is not the owner. | `400 ARCHIVE_INVALID`, `reason: "signer"`. |
| MS-5 | Commit an archive with one envelope removed (digest mismatch). | `400 ARCHIVE_INVALID`, `reason: "digest"`, `channel_id` set. |
| MS-6 | Commit an archive with one ciphertext byte changed. | `400 ARCHIVE_INVALID`, `reason: "signature"`, `id` set. |
| MS-7 | Reserve a community id that already exists on the new host. | `409 ALREADY_EXISTS`. |
| MS-8 | Valid move, then `GET /channels/{cid}/messages` on the new host. | Same ids, signatures and ciphertext as on the old host; `group_id` of the channel `null` until a device registers a group. |
| MS-9 | After `move/complete`, any community route on the old host. | `410 COMMUNITY_MOVED`, `details.host` the new host; `GET /communities/{id}/move` serves the notice without a token. |
| MS-10 | Old host, 30 days after `moved`. | Envelopes and attachments deleted; redirect still served. |
| MS-11 | Moved `degradedContinuity` message; the author's home server answers point-in-time validity. | New host resolves it per core §11.4 and emits `message.verification`. |
| MS-12 | Member without `READ_MESSAGE_HISTORY`, `joined_at` T, after the move. | No envelope before T is served (§3.4). |
| MS-13 | Personal archive segment requested with another actor's session. | `404 NOT_FOUND`. |
| MS-14 | Import envelope with `mention_hints` set, or with an `import_id` of another channel. | `400 VALIDATION_FAILED`. |
| MS-15 | Import of 10 000 messages into a channel with slow mode and members online. | Accepted at the import rate; no mention counts, unread bumps or pushes. |
| MC-1 | Client receives `community.move` `moved` with a valid notice. | Space list entry's host replaced, FSAT obtained, groups joined, history readable with existing keys, system entry shown. |
| MC-2 | Notice signed by someone other than the known owner. | Not followed; old entry kept; logged. |
| MC-3 | Valid notice only via an inbox item (old host gone). | User is asked before the client follows. |
| MC-4 | Moved envelope whose author's home server is unreachable, bundled cert valid at signing time. | Shown as `historicallyVerified`. |
| MC-5 | Build a personal archive with one host unreachable. | Archive built from the local store; that host's channels `complete: false`. |
| MC-6 | Import a personal archive on a new provider with only the export code (no vault). | All envelopes decrypt and verify; keys added to the new vault. |
| MC-7 | Archive signer has a confirmed redirect to the importing actor. | Signer's messages shown under the importing actor, "sent as <old FID>" on hover. |
| MC-8 | Archived envelope whose `channel_id` differs from its segment's `origin_channel_id`. | Not shown (`rejected`). |
| MC-9 | Render an imported message whose source name equals a member's name. | Source name, neutral avatar, "Imported from <app>", no profile link. |
| MI-1 | Convert the reference DiscordChatExporter JSON vector. | Generic import document equal to the expected vector (counts, authors, replies, reactions, attachments). |
| MI-2 | Convert the reference Discord data package vector (JSON and CSV variants). | Only the requester's messages, per conversation. |
| MI-3 | Run a community import of MI-1's output. | One envelope per message, each with the `imported` block; order by `ts`; `source_sha256` recorded. |
| MI-4 | Re-run an interrupted import with the same `import_id`. | No duplicates (`client_ref` derived from `import_id` and `source_id`). |

Reference vectors for MI-1 and MI-2 go in `import-vectors/` (task H9-I1).

### 8.13 Open questions (H9)

Each has a recommendation, which the text above assumes; answering "yes" accepts it.

**Q-H9-1. What goes into a personal archive.** Options: (a) only your own messages, as today;
(b) your DMs and group DMs in full, plus your own messages in communities; (c) (b) plus the full
history of the community channels you can read, chosen per community. *Recommendation:* (c), with
all communities ticked by default. You could read all of it anyway (§4.13 "Members"), and "keep
every word" means the conversation, not half of it. It stays private to you.

**Q-H9-2. Who may move a community.** Options: owner only; owner or any admin with
`ADMINISTRATOR`. *Recommendation:* owner only, with the sensitive-action confirmation, because a
move is as drastic as deletion. Admins can still fork from a mirror if the owner is gone (§8.8.2).

**Q-H9-3. What the old host keeps.** *Recommendation:* the old host serves nothing after the move,
deletes the content after 30 days (so a failed move can still be repeated from it), and keeps the
redirect for 365 days.

**Q-H9-4. `degradedContinuity` messages in a community move.** Q12 (closed 2026-12-13) says such
content never leaves its host until resolved. Options: (a) keep that rule, so these messages are
left behind and lost when the old host goes; (b) move them still marked as unverified, and the new
host takes over the resolution (core §11.4 allows migrating them). *Recommendation:* (b), for
community moves only; it changes nothing for re-signing or `messages.p2mb`.

**Q-H9-5. Mirrors.** *Recommendation:* the owner's keeper mirrors the owner's communities by
default (stored only on the owner's own machine), so a vanished host can be replaced; other
keepers mirror only when switched on.

**Q-H9-6. Claiming imported messages.** Should a member be able to mark imported messages as
"this was me"? *Recommendation:* not for air day. Imported messages stay under the source name;
a self-claim (shown as "claimed by <member>, not verified") can come later.

**Q-H9-7. Sources at air day.** *Recommendation:* DiscordChatExporter JSON (community moves) and
the Discord data package (personal), both in the desktop app and a CLI; Telegram, Slack and
Matrix after air.

*Note for the core authors (not a question):* core §12 is actor-centric and has no notion of moving
a context (a community) between servers; this chapter defines it at the extension level, which
core §12.1 permits ("which messages can be moved is up to p2 extensions"). Core §12.7 does not say
whether an export tarball may hold extension files beside `messages.p2mb`; §8.9.4 assumes it may.
