<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.3 Groups and scopes

#### 4.3.1 Group kinds

| Kind | Members (devices) | Host |
|---|---|---|
| `scope` | Every device of every community member who has `VIEW_CHANNEL` in the scope's channels | Community host |
| `dm` | Every device of every participant | DM host |
| `personal` | Every device of one actor | The actor's provider |

A device is a session that has a credential (has published at least one key package or joined
a group). Its entitlement ends when the session is revoked or retired (§5.10.6).

#### 4.3.2 Scope identifier

Every `text` and `announcement` channel, and every `voice` channel on a host that implements
[harmony-voice](../../harmony-voice.md), belongs to one scope. Two channels with the same scope
id always have the same members. The host computes:

```
scope_id = SHA-256( JCS( {
  "context": "harmony-chat.v0.scope",
  "community_id": <community id>,
  "view": [ { "type": <"role"|"member">, "id": <id>, "effect": <"allow"|"deny"> }, ... ]
} ) )
```

`view` lists, for each overwrite in the channel's effective overwrite list (§2.5.3) whose
`allow` or `deny` contains `VIEW_CHANNEL`, one entry with the corresponding effect, sorted by
`type` then `id` (byte order). Overwrites that do not touch `VIEW_CHANNEL` are omitted. Base
permissions are the same for every channel of the community, so they do not enter the hash.
The scope id is encoded as `b64u` in JSON.

All public channels of a community (no `VIEW_CHANNEL` overwrites) thus share one scope and one
MLS group. Channels with identical visibility rules share a group even when they are in
different categories.

#### 4.3.3 Desired membership

For each group the host maintains the desired device set `D(g)`:

- `scope`: devices of members whose resolved permissions (§2.5.4) include `VIEW_CHANNEL` for the
  scope's channels.
- `dm`: devices of all participants.
- `personal`: all devices of the actor.

Only approved devices (§4.2.7) count: an unapproved device is in no `D(g)`.

The host learns an actor's devices from the actor's provider (`GET /mls/devices/{fid}`,
§5.10.2), refreshed at least every 10 minutes while the actor is a member of something on the
host, and immediately on `POST /me/devices/{session_id}/retire` or a gateway identify from a new
session of that actor. For actors on the host itself, the host is the provider and knows its
devices directly.

The host also tracks the actual roster `R(g)` by processing every accepted commit with an MLS
public-group view (openmls `PublicGroup`). The difference drives reconciliation (§4.4.3).

#### 4.3.4 Creating a scope group

When a channel is created or its effective overwrites change, the host computes its scope id.
If no active group has that scope id, the host sets the channel's `group_id` to `null` and
sends `mls.group_needed` to one online device in the new `D(g)`, preferring the device of the
actor who made the change. That device:

1. Creates an MLS group with itself as the only member and the `harmony_group` extension.
   The group id is 16 bytes: 8 random bytes *r*, then the first 8 bytes of
   SHA-256("harmony group id v1" ‖ 0x00 ‖ *r* ‖ the host's domain). It names the host: a
   client that knows the group at that host MUST refuse the same id claimed by another host,
   also while nothing was read or written in the group. Ids of earlier versions are all random
   and name none.
2. Registers it with `POST /mls/groups` (§5.10.3), sending the epoch-0 GroupInfo.

The host then sets `group_id` on every channel with that scope id, emits `channel.update`,
and reconciles to add the other devices. Sending to a channel whose `group_id` is `null` fails
with `GROUP_PENDING`; clients wait for `channel.update` and resend automatically, showing the
message as "sending".

If the leased device does not register a group within 30 seconds, the host leases another.

#### 4.3.5 DM groups

DM groups are created like scope groups (§4.3.4): after `POST /dms` the host sends
`mls.group_needed` (`kind: "dm"`) to the creating device, which creates and registers the group.
The host then sends that device a reconcile lease (§4.4.3) that adds every device of every
participant, so all of them come in with the first commit and its Welcome. Devices without an
available key package join later by external commit (§4.4.5).

(v0.2) Only **accepted** participants are in `D(g)`: a participant of a DM joins the group when
they accept the request (§3.3.1), not before.

#### 4.3.6 Permission changes and scope rebuilds

- Role assignment, role permission changes, joins, kicks, bans and leaves change `D(g)` for
  existing groups. The host reconciles (§4.4.3). Scope ids do not change.
- Changing a channel's effective overwrites (or a category's, for inheriting channels), or a
  channel's `inherit_overwrites` or `parent_id`, can change the channel's scope id. The channel
  then moves to the group of its new scope (created per §4.3.4 if needed). Earlier messages stay
  encrypted under the old group's history keys; members of the new group who lack them request
  them (§4.6.4).
- A group whose scope no longer has any channel is archived: the host accepts no more commits or
  content for it, but keeps its commits so late devices can still process them.

#### 4.3.7 Personal group

Every actor has one personal group on its provider, holding all its devices. It carries:

- the vault key to new devices (§4.9),
- device sync: a device's history keys copied to the actor's new devices (§4.5).

A device accepts a personal group (makes one, joins it, takes a Welcome) only from its own home
server, with `fid` its own FID, and with leaves of its own actor only; it refuses a commit that
gives the group a leaf of another actor. It sends `device_sync` and `request_key` (§4.6.5) only
while **every** leaf is an approved (§4.2.7), unrevoked device of the actor, and otherwise keeps
them until that is so. It takes neither from a device that is not approved.

Its first device creates it on first login, like §4.3.4 (the provider sends `mls.group_needed`
with kind `personal`). The event goes to that device's session only, and a client publishes its
approval root and first key packages before its gateway connection is up; so while the actor
has no personal group, the provider sends the pending lease again (or a new one) when an
approved device of the actor subscribes.

#### 4.3.8 DM request key (v0.2)

A message request (§3.3.1) is delivered before the recipient's devices are in any group. Its
first message is therefore sealed with HPKE (RFC 9180) to a key the recipient published for that
purpose, the **DM request key**, which nobody but the recipient's approved devices can open.

- **Algorithm.** HPKE base mode, KEM `MLKEM768-X25519` (X-Wing, the same hybrid KEM as the MLS
  ciphersuite of §4.2.1), KDF HKDF-SHA256, AEAD AES-128-GCM. The key is a post-quantum hybrid, so
  a recorded request cannot be opened later. `info` is `"harmony-chat.v0 dm-request" 0x00 <to>`
  with `<to>` the recipient's FID; `aad` is `<from> 0x00 <channel_id>`.
- **Statement.** The public key is published in a statement signed (hybrid signature, §4.2.6)
  by the identity key of an **approved device** of the actor (§4.2.7):

```json
{ "context": "harmony-chat.v0.dm-request-key", "fid": "bob@example.org",
  "key_id": "01JE...", "kem": "mlkem768-x25519", "public": "<b64u>",
  "session_id": "s7f3a9c1", "serial": "1764720000", "issued_at": 1764720000000,
  "signature": "<b64u hybrid signature>" }
```

  `key_id` is a ULID. `serial` is the serial of the signer's ID-Cert (as `uint64s`, §1.4).
  `signature` covers the JCS of the object without it.
- **Publishing.** `PUT /me/request-key` (§5.2). The provider checks that the statement is for
  the caller's actor, that `session_id` is the caller's own approved session, and the signature
  against the certificate `serial` (`SIGNATURE_INVALID`, `NOT_ENTITLED`). The actor has at most
  one published key, and the first device to publish one wins: while a key is published, a
  statement for another `key_id` is refused (`ALREADY_EXISTS`); one for the same `key_id` with a
  newer `issued_at` replaces it. With `replaces: "<key_id>"` in the request a statement for another
  key is taken if the named key is still the published one (`ALREADY_EXISTS` otherwise). `GET /actors/{fid}/request-key` serves the current one without
  authentication, like device approvals (§5.10.7).
- **Checking.** A sender MUST verify the statement before sealing: the certificate's chain to the
  actor's home server (core §9.5), the signature, and that `session_id` is approved with that
  certificate's key in the actor's approval statements (§4.2.7). It also pins nothing: a request
  key is checked every time.
- **Sharing.** The private key is shared by the actor's own devices, never with the provider. A
  device that has none and cannot find a published statement signed by itself or by a device
  that shares it generates one and publishes it. It goes to the actor's other devices in the
  personal group (§4.3.7) in `device_sync` part 0 (`request_key`: `{ "key_id", "public": b64u, "private": b64u }`,
  §4.6.5) and in a `request_key` application message to the personal group whenever it changes.
  A receiver MUST check that the sender is a device of its own actor.
  A device verifies the served statement like a sender before it goes by it, and deletes no private
  key because of it, except one it made itself and has not published: a request in the inbox may be
  sealed to any other. A device publishes a key it could not publish again instead of making
  another, and SHOULD keep at least the last four published keys, dropping unpublished ones first.
- **Rotation.** Whenever a device of the actor is retired (§5.10.6), its session ends, or
  approvals are reset (§4.2.7), the provider unpublishes the actor's key before it announces the
  change (`device.remove`, `device.reset`). An approved device that finds no published key, on
  that event or when it is next ready, generates a new one and publishes it. Several devices
  may race; the provider keeps the first (see *Publishing*). Only the device whose key was
  published sends it to the actor's other devices in the personal group, catching up with the
  group first if a commit moved it on; the removed device can no longer fetch it. A device that
  lost the race drops its key and uses the published one, which reaches it from the winner.
  A device replaces the published key (`replaces`) at once when its statement no longer verifies, at
  most once a week for statements signed by the same session: two devices that each take the other for
  revoked would otherwise replace each other's key forever. That a certificate or an approval cannot
  be fetched is no reason. If the device signed the statement itself and has the private half, it
  publishes a new statement for the same key instead. It also replaces the key, at most once a week,
  when it has been online in the personal group for 10 minutes and still lacks the private half. If
  the provider answers `ALREADY_EXISTS`, it drops its new key and uses the published one.
  Since any remaining device rotates, an offline device does not stop the rotation, and if all
  were offline the first one to be ready makes the key. Devices keep the private halves of the
  last 4 keys so that items already in the inbox can be opened; items sealed to a key the
  device no longer has show without preview.
- **Payload.** The plaintext (JCS) is a signed object of the sender's device:

```json
{ "context": "harmony-chat.v0.dm-request", "from": "alice@a.example",
  "to": "bob@b.example", "host": "a.example", "channel_id": "01JE...",
  "channel_type": "dm", "display_name": "Alice", "text": "hi Bob",
  "session_id": "s1", "serial": "1764720000", "sent_at": 1764720000000,
  "signature": "<b64u hybrid signature by the session's identity key>" }
```

  `text` is at most 2000 characters, plain (no formatting, no attachments). The recipient checks
  `to`, `from`, `host` and `channel_id` against the item and the signature against the ID-Cert,
  and shows the message as *unverified* until it has accepted and the message arrives in the
  group through the checks of §4.8.
- **Fallback.** If the recipient has published no request key (an older client), the request
  carries no preview: the recipient sees the sender and "wants to message you".

#### 4.3.9 Which group belongs to a channel

The host names a channel's group (`group_id`). A client MUST NOT rely on that alone. Before it
encrypts anything for a channel (messages, edits, reactions, content rules, the media keys of
[harmony-voice](../../harmony-voice.md) §6), and before it answers a history request (§4.6.4), it
compares the group's `harmony_group` extension (§4.2.3) with the channel:

- `host` is the host the client has the channel from,
- for a DM: `kind` is `dm`, `channel_id` is the channel, and every leaf belongs to a participant
  of the DM (below),
- for a community's channel: `kind` is `scope`, `community_id` is the channel's community, and
  `scope_id` is what the client itself computes (§4.3.2) from the effective overwrites
  (§2.5.3) it has for the channel. If the channel inherits from a category that the client does
  not have, the list is a denial of `VIEW_CHANNEL` for `@everyone`. If its parent is something
  else than a category of the same community, or if there are permission bits that the client
  cannot read, that is a mismatch: nothing is encrypted for the channel, and it is not shown as
  private.

A client that marks channels as private MUST take the mark from the same overwrites as the
`scope_id`, so that it never shows a channel as private while encrypting for everyone, or the
reverse. When the client reads a channel again, for whatever reason, and finds that it is no longer
private or that its scope is another one, the application MUST be told, also without a
`channel.update` from the host.

**A private channel that is opened.** A message, an edit or a reaction that the user began while the
channel was private MUST NOT be encrypted for a channel that is public by then. The client sends
nothing, says so, and keeps the text; whoever sends it again does so knowingly. A call in the
channel sends no media until the application has taken the news, and then goes on.

So a host that wants a channel encrypted for other members has to show other permissions for it.

A mismatch is normal for a moment while permissions change. The client waits, reads the channel
again, and gives up only when they do not come to fit within about 20 seconds. A host SHOULD send
`channel.update` for every channel whose `group_id` changed, also for those that inherit from a
changed category.

**The people of a DM.** The two participants of a 1:1 DM never change: a client keeps those it saw
at first use and ignores a later list with others. The participants of a group DM can change; the
client MUST show each change in the chat, since the host could have made it. A list of a group DM
MUST name everyone in it, with those who have not accepted yet in `pending_recipients` (§3.3.1),
who belong to the DM like the others. A client ignores a list of a group DM without that field:
older hosts leave them out there. A client refuses a
commit that gives a DM's group a leaf of anyone else. If a tree it joins has one, the group is held
(§4.2.7): the client encrypts nothing for it, makes no media keys and answers no history request
until that leaf is gone or its actor is a participant. Someone who just left a group DM still has
leaves for a moment: as in §4.3.10 the client sends nothing meanwhile, and says nothing for about
10 seconds after the host dropped them.

**The people of a community.** See §4.3.10.

**Homes.** The *home* of a group is its host with its community or DM channel:
`{ "host": "a.example", "community_id": "01JE..." }` or `{ "host": ..., "channel_id": ... }`. A client
keeps the home of every group it was in for as long as it keeps keys of it, and refuses to join a
group whose id it knows with another home. The home of a channel is that of the first group with
which the client wrote in it or read a valid message in it; a channel whose id is known with
another home (a DM that is now said to be a community's channel) is a mismatch for good. The home
of a group with which nothing was ever written or read gives way to another one, so that a host
cannot block a group by naming its id first; the home of any other group is never replaced, nor that
of a group whose id names its host (§4.3.4).

Until clients that make ids without a host are gone, a provider accepts a new group whatever host its
id names. A member can therefore block a scope of its own provider with a group whose id names
another host: other clients refuse to join it. Later, providers refuse a new group whose id does not
name them.

A client limits how many groups of one host it notes without ever having written or read in them.
When it is full, the oldest notes of groups it no longer has make room. Keys from the user's own
devices or backup are never refused for that limit.

#### 4.3.10 No hidden members of a community

Everyone who can decrypt a community's chats is visible to its members. The host decides who is a
member, but it cannot add someone in secret.

**Known members.** A client keeps, for each community, the people the host named as members: in the
member list, in `member.add` or `member.update`, or as the answer to
`GET /communities/{id}/members/{fid}`. `member.remove` and the answer "not found" take a person out.
The client stores this, so that it asks nothing again after a restart.

**Before anything is sent** in a group of the community, the client compares the FIDs of all leaves
with the known members. It asks the host about each person it does not know: one by one for a few,
with the member list for many (and then one by one about those the list leaves out).

- *The host names the person:* they are a known member.
- *"Not found":* the group is held (§4.2.7) until the person's leaves are gone or the host names
  them.
- *No answer* (a network error, a 5xx): nothing is sent, and that is an ordinary error that can be
  tried again. The client does not say that anyone is hidden.

A commit that adds a person who is not known is **not** refused: it may arrive before `member.add`.
A held group goes on processing and making commits, so that the person can be removed.

**Groups in use.** When the permissions of a channel change, it gets another group (§4.3.2). The old
one stays as it is, and the host has nobody removed from it. A group is *in use* while a channel of
the community names it. Only those count for the member list and for what the user is told below.
The comparison above is made in every group, at every use.

**Someone who leaves or is kicked** has leaves in the groups in use until a member's commit removes
them.
Until then the group is held like any other. As this normally takes less than a second, the client
waits and says nothing for about 10 seconds; after that it tells the user who it is. There is no
exception beyond that: a host could otherwise name a person for a moment and keep them in secret.

**A call** in a held group goes on as soon as nothing holds the group any more, whichever way the
client heard about the person or got the missing certificate.

**The member list a client shows** is the host's list and everyone with a leaf in a group in use
that the client is in, whatever the host says about them. A person who left is shown until their
leaves in those groups are gone.
