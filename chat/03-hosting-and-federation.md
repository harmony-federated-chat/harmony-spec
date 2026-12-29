<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 3. Hosting and federation

### 3.1 Hosts

Every community lives on exactly one host, chosen at creation (the creator's provider, or any
harmony-chat server the creator has an account or FSAT on). Every DM and group DM lives on the
provider of the participant who created it. The host stores the community, enforces
permissions, orders messages, relays MLS handshake messages and serves the gateway events.

Who may create communities on a host is the host's policy, advertised without a token by
`GET /server` (§5.3) as `community_creation`: `local` (`everyone` or `admins`: the host's own
actors, `admins` meaning the host's administrators) and `foreign` (`nobody`, `allowlist` or
`everyone`: actors of other servers), with `foreign_allow` listing the domains `allowlist`
admits. The default is `local: everyone`, `foreign: nobody`. The same object, plus
`can_create_community` for the caller, is in the `ready` dispatch under `server` (§6.3.1). A client
that wants to create a community on a host other than its provider checks the policy first and
then creates it there with an FSAT (§3.2).

A client keeps one gateway connection to each host it has communities or DMs on, plus one to
its provider. On its own home server it identifies with its HSAT; elsewhere with an FSAT.

### 3.2 Members from other servers

An actor from another server acts in a community with a foreign-server session (core §6.8):

1. The client obtains an FSAT from the host with a key trial using its current session ID-Cert.
   The host checks the ID-Cert's revocation status with the actor's home server (core §6.8,
   §9.7.1) before accepting any write.
2. The host maps the FSAT to the device `(fid, session_id)` named by the ID-Cert.
3. The host verifies every signed object from that device against the actor's ID-Cert, using
   its certificate cache (core §9.6), and refreshes status per core §9.7.
4. The host MUST re-check status of every member device's ID-Cert at least every 24 hours and
   when it receives an Actor Certificate Invalidation for it. Revoked or expired sessions are
   removed from all groups (§4.4) and their FSATs invalidated.

There is no server-to-server chat protocol. Clients talk to each host directly, and the only
cross-server calls are the core ID-Cert lookups and status checks the hosts already perform.

#### 3.2.1 Blocking servers in a community

A community has a `federation_policy`, `{ "mode": "open" | "blocklist" | "allowlist",
"domains": [..] }`, set with `PATCH /communities/{id}` (`MANAGE_COMMUNITY`). Actors of the host are
never limited by it; the host's own server-wide lists apply first.

A member whose server the policy excludes **keeps the membership**, so that lifting the block
brings the member back, but is served nothing of the community while it lasts:

- requests are refused with `MISSING_PERMISSION` (MLS group routes answer `NOT_FOUND`);
- the member is no viewer of any channel: no gateway events of the community, no push
  notifications, and not shown as present to the others;
- its devices are not wanted in the community's groups. After a change of the policy the host
  voids the pending leases of the community, has the excluded devices removed (new keys) and
  sends `channel.delete` to them, or `community.create` (the community as in `ready`) and then
  `channel.create` to members let back in;
- it is put out of voice channels of the community;
- `ready` and `GET /me/read-states` leave the community out; they do not fail.

#### 3.2.2 Closed communities (v0.2, optional)

An administrator of a host may close a community, and open it again. While it is closed, nobody is
served anything of it, its owner included, as in §3.2.1. Requests are refused with
`MISSING_PERMISSION` (`details.permission` is `CLOSED`) or `NOT_FOUND`. Memberships and messages stay.
Members get `community.remove` with the reason `closed`, and `community.create` when it opens
again. A client SHOULD keep the community in the actor's space list for as long as it is closed.

#### 3.2.2 Blocking servers on a host

A host's administrator may block a server for the whole host, with or without the domains below
it. The block comes before every community's `federation_policy` and works at once. For actors of
a blocked server the host:

- refuses new sessions, and ends the ones there are;
- serves nothing, sends no gateway events and no push notifications, and ends their calls;
- voids their pending leases and has their devices removed from the host's groups (new keys);
- refuses new DMs with them, and may delete DMs and message requests that are not accepted;
- does not accept their webhooks and invite links.

Memberships and accepted DMs are kept. After the block is lifted, a device is wanted in the groups
again only when it has signed in again. A block does not take back what was already delivered, and
does not keep the host's own actors from using the blocked server.

### 3.3 Finding people and DMs

To start a DM with `bob@other.example`, Alice's client:

1. Resolves Bob's provider via core service discovery (core §7.2) for the service
   `harmony-chat`. If none is registered, Bob cannot receive DMs and the client says so.
2. Looks for an existing DM: `GET /dms?with=bob@other.example` on Alice's provider and on
   Bob's provider (Bob's provider answers only for DMs it hosts that include the caller). If
   one exists, it is reused.
3. Otherwise creates the DM on Alice's provider (§5.6) and posts an inbox item to Bob's provider
   (§5.13) so Bob's clients learn about it. Bob's devices join the DM's MLS group (§4.3.5) only
   when Bob accepts (v0.2: §3.3.1; before v0.2 they were added at once).

Bob's clients read the inbox when they connect and whenever the provider sends `inbox.item`.
For each item they check the DM on the named host with an FSAT (`GET /dms`), add it to the DM
list, connect to that host (§3.1) and delete the item. A client connects by itself only to the
sender's server or to a host already in its space list. An item that names another host is shown
to the user as a message request (§3.3.1) that names that host, and the client connects there only
when the user accepts it. The `host` of an item is the server the DM is on, which for a group DM
need not be the sender's.

If Alice and Bob start a DM at the same moment, each creates one on their own host before
seeing the other's inbox item, and two `dm` channels connect the same pair. The one with the
smaller channel id (a ULID, so the one created first) is canonical:

- `start_dm` returns the canonical DM, and clients list it.
- The other is hidden while it has no messages, and stays listed once it has any, so no
  message is lost from view.
- New messages go to the canonical DM, and a client never creates a DM when it finds one in
  step 2.

#### 3.3.1 Message requests (v0.2)

A DM from someone the recipient has not agreed to hear from is a **request**. Nobody can put
a conversation, or their own devices, in front of another person without that person accepting.

**What a request is.** `POST /dms` (§5.6) creates the channel on the creator's host as before,
but every participant other than the creator is **pending** (`accepted: false`) until they
accept. Pending participants:

- are not in `R(g)` or `D(g)` (§4.3.3): the DM's MLS group holds only the creator's devices, no
  key package of a pending participant is claimed and no device of theirs is looked up;
- receive no `dm.create` and no message, typing, presence, read or reaction events for the
  channel, and the host answers every read, send, typing and read-state route for the channel
  with `NOT_FOUND`;
- can see the channel in `GET /dms` (so that they can check a request), with `request: true`.

The creating client then posts an inbox item to the recipient's provider (§5.13). Its kind is
`dm.request` and it carries the **first message** sealed to the recipient's DM request key
(§4.3.8). The recipient's provider decides whether the request skips the requests list
(below); the host does not.

**Who skips the request.** The recipient's provider alone decides, for requests from its own
users and from other servers alike; a remote server cannot skip the rule by posting a `dm` item
or by claiming consent. The first of these that applies makes the item a plain `dm` item
(the recipient's client accepts it itself, without showing a request); otherwise it is stored
as `dm.request`:

1. The sender is blocked: the item is dropped (§5.13).
2. **Consent** is recorded for the sender (`chat_dm_consent`): the recipient accepted a request
   from them, accepted their personal invite (§5.7: an invite the recipient made, used by the
   sender), or started a DM with them (the recipient wrote first).
3. The recipient's setting `dm_from` (§5.6) is `anyone`.
4. The sender and the recipient are both members of a community hosted by the provider whose
   `allow` toggle (§5.6) is on. A toggle without a value is on when `dm_from` is `community`
   and off otherwise. Communities hosted on other servers are not known to the provider and do
   not count; clients MUST NOT apply this rule themselves.

The default for `dm_from` is `nobody`: everyone not covered by consent sends a request. The
value `friends` is reserved; servers answer it `VALIDATION_FAILED` until a friends feature
exists.

**Group DMs.** Adding someone (`POST /dms` with more recipients, or `PUT
/dms/{cid}/recipients/{fid}`) is a request for each new participant, with the same rules. A
pending participant joins the group's MLS only on accept.

**Accepting.** The recipient's client calls `POST /dms/{cid}/accept` on the host (§5.6) and then
`POST /inbox/{id}/accept` at its provider, which records consent. The host sets `accepted`,
sends `dm.create` to the recipient and `dm.update` to the others, and the group is
reconciled (§4.4.3): the recipient's devices join like any participant added to a group DM
(§4.3.5), and request the keys of earlier messages, so the first message, which the creator also
sent normally into the group, becomes readable by the normal MLS and credential checks (§4.8).
The sealed copy in the request is shown until then.

**Ignoring and blocking.** *Ignore* keeps the request in the requests list (`PATCH /inbox/{id}`,
`ignored: true`) without a notification or unread count. *Block* blocks the sender (§5.6),
removes all their items, and may report the request (§4.11, §5.13). Neither tells the sender.

**While a DM is a request**, the recipient's client MUST NOT, and the recipient's provider and
the host do not let it:

- tell the sender whether the request was read: the client makes no request to the sender's host
  or provider for a request (not for its profile, avatar, or the DM), and the sealed first
  message and the display name come from the item;
- send read receipts, typing or presence to the sender;
- load attachments, embeds or link previews, or fetch any link in the first message;
- show the first message other than as plain text marked *unverified*.

The sender's client sees the DM as "waiting for an answer"; the host lets a creator send at most
one message (§7) to a channel with only pending participants, so that a request cannot become a
stream. Hosts MUST NOT reveal to the creator whether the item was delivered, shown, ignored or
dropped.

**Existing DMs.** A server upgraded to v0.2 treats every DM and group DM participant as accepted
(migration). Clients treat a DM they already have as accepted, whatever an item says.

**Personas.** A DM created as a persona (§2.11.5) carries the persona certificate in the same
`POST /dms`. The request's `display_name` is then the persona's name (absent for a persona without
one), never the root profile's, and
`GET /dms` shows the certificate in `personas` to the pending participant as it does to others.

**Is this DM a request?** `GET /dms` marks channels where the caller has not accepted yet with
`request: true`, and lists the participants that have not accepted in `pending_recipients`.
Any feature that depends on both sides taking part (read receipts, typing, presence) MUST check
that no participant is pending (`dm_is_request`).

### 3.4 What the host stores and sees

The host stores ciphertext and metadata only. The host sees:

| Visible to the host | Not visible to the host |
|---|---|
| Community name, description, icon; channel and category names, topics, positions; role names, colors, permissions; overwrites | Message text, replies, embeds, mentions inside content (except `mention_hints`) |
| Member list, nicknames, join times, bans, invites | Attachment contents, names, types and dimensions (the encrypted blob size is visible) |
| Envelope metadata: author, device, time, channel, kind, target of edits/reactions, sizes, attachment ids, `mention_hints`, opaque reaction tags and counts | Reaction emoji |
| Typing, presence, read state | History keys, MLS epoch secrets, vault contents |
| MLS group membership (handshake messages are public, §4.2) | |
| Reported messages, after a member reports them (§4.11) | |
| Custom emoji and stickers: names, descriptions and the public images (§2.16); pins: channel, message id, who pinned and when (§2.17) | That a message uses an emoji or is a sticker; reactions with custom emoji (all inside the ciphertext; what the host sees of an emoji from outside the community: §4.13) |
| Thread and forum post names, who started them, archive and lock state, the message a thread started from, and which thread each message belongs to (`thread_id`, §2.18) | The messages in a thread and a forum post's first message (all ciphertext, like any message); the thread's read positions are visible like channel ones |
| Custom status (text, emoji, expiry) and activity (§2.19), shown with presence | (nothing: both are plaintext by design) |
| Push subscriptions (endpoint and keys of each device, §2.21.1), notification settings (§2.21.3), and the timing and size of every push: *that* something happened in a channel and when | Message text, names and the sender (the push payload is content-free, §2.21.5). The push service sees only the endpoint, timing and the encrypted payload size, never the channel or kind |
| Webhooks: name, picture, channel, creator, and the **plaintext** of every message posted through one (§2.20.2); bot command names, descriptions and options (§2.20.3) | That a member invoked a command, its options, and the bot's answer (ordinary encrypted messages, §2.20.4) |
| Moderation actions and their reasons (the audit log, §2.12), slow-mode and timeout state, host auto-moderation rules (§2.15a) | The content rules of §2.15b (encrypted with the channel keys) |

Read positions (§2.10.1, v0.2) are shared with the other people in a conversation unless the actor opted out; the host sees them either way.

History rule (host-enforced): a member without `READ_MESSAGE_HISTORY` in a channel MUST NOT be
served messages, edits, reactions or attachments of that channel created before the member's
`joined_at`. DMs have no such limit for current participants (a group DM participant added
later sees earlier messages, as in Discord).

### 3.5 Ownership transfer

The owner transfers ownership with `POST /communities/{id}/owner` (§5.3). The new owner MUST be
a member. The old owner keeps their roles. If the owner's account is gone (deleted, or its home
server unreachable for 30 days), the host operator MAY assign a new owner through server
administration; this is outside the protocol. Deleting a community is owner-only.

Moving a community to another host: §8.7 (Q8).
