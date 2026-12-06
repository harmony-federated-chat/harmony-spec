<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.11 Profile pages and personas (v0.2)

#### 2.11.1 Profile fields

A profile (§2.8) has, besides `display_name`, `avatar` and `bot`:

- `bio`: text, 1–256 characters, newlines allowed, other control characters not. (v0.2)
  Clients render it with the message Markdown of §2.9.6, never as HTML; a client without
  Markdown shows it as plain text. Mentions and custom emoji in a bio show as plain text,
  since a profile has no community to resolve them in. An empty string clears it, like `null`.
- `banner`: the ID of a public image of the provider (§5.12), shown as a wide strip above the
  profile. The same rules as `avatar` apply: the server checks that the image exists
  (`VALIDATION_FAILED` otherwise) and re-encodes it (§5.12). Clients crop it to a wide strip.

`PATCH /me/profile` takes `bio` and `banner` next to the old fields; an absent field is left
alone, `null` clears it. The account-name fallback of §2.8 only concerns `display_name`: a missing
chat `bio` or `banner` stays missing.

#### 2.11.2 The profile page

A client shows an actor's profile page when the user picks the actor's name or picture in a
message, the member list or a DM. It SHOULD show:

- display name, avatar, banner, bio, and a bot marker for `bot` actors (also next to the name on
  messages and in member lists);
- the actor's server, `Fid::host()` of its FID (the visible domain name with its port, core
  §5.2), because the actor may not be of the viewer's server;
- presence and custom status where the client has them (§2.10);
- the mutual communities: the viewer's own communities in which the actor is a member. The
  viewer's client computes them with `GET /communities/{id}/members/{fid}` on each of its own
  communities. The actor's home server does not know them, and MUST NOT be asked;
- in a community: the actor's roles there and `joined_at` (§2.6);
- if the actor presents a persona there (§2.11.3): the persona's profile, a "Persona" marker, and
  the root identity, always visible (core §8.1: the root cannot be hidden), as the FID.

The profile of an actor of another server comes from that actor's provider (§3.2: `GET
/actors/{fid}/profile` on its home server); the viewer's own provider is not involved. A client
that cannot reach it shows what it has (the persona certificate, the name from the member list)
and says that the rest is unavailable.

The account creation date is not part of the profile and is not shown: it would tell every
server and member how old an account is.

#### 2.11.3 Persona profiles

Each persona (core §8.2) has its own full profile: `display_name`, `bio`, `avatar`, `banner`.
Wherever a persona is presented, its profile is the profile page's content, not the root's: the
fields come from the persona certificate (§2.6, §2.11.4), so a reader needs nothing from the
home server and learns nothing about the actor's other personas. A field the persona lacks is
empty; it is not filled from the root profile (that would link the two). Display name and bio
follow the root profile's rules, `avatar` and `banner` are public image IDs on the actor's
provider (§5.12); the provider checks that they exist when the persona is created or changed.

When the user edits a persona, the client signs a new certificate with the new profile for
every community and DM in which the persona is presented and puts it there (§5.4, §5.6). The
old certificate stays valid until it expires; hosts keep only the latest.

#### 2.11.4 Persona certificates (v0.2)

The certificate statement of §2.6 changes as follows:

- `profile` carries `display_name`, `bio`, `avatar` and `banner` (every field a persona has).
- `scope` is `chat:<community id>` or `dm:<channel id>` (§2.11.5).
- `expires_at` (UTC seconds, required) ends the certificate's validity. The default lifetime a
  client chooses is 14 days, the longest a host accepts is 30 days after `issued_at`. A client
  MUST NOT show a persona from a certificate whose `expires_at` is in the past or whose
  lifetime exceeds 30 days, and shows the root identity instead. A host answers `PUT` with an
  already expired or over-long certificate with `VALIDATION_FAILED`, and does not return an expired
  certificate in `Member` (`persona: null`).
- A client re-issues its personas' certificates before they expire: when it starts and then at
  least hourly, for every presented persona whose certificate has less than half of its
  lifetime left (with a new `issued_at`, `expires_at`, and the persona's current profile).
- Verification, by clients and hosts alike: signature with the key of the ID-Cert named by
  `session_id` and `cert_serial`; that ID-Cert chains to the actor's home server, was valid at
  `issued_at`, and the session was not revoked before `issued_at` (core §9.5, so a session
  certificate renewed or expired since does not hide a valid persona certificate); `fid` is the member's; `scope` is the one the certificate was found in;
  `issued_at` is not more than 5 minutes in the future; `expires_at` is in the future.

#### 2.11.5 Personas in DMs

A DM (`dm` or `group_dm`) takes part in the same persona mechanism, with the scope
`dm:<channel id>`. A participant presents the root identity or one persona in each DM it takes
part in. Its choice binds to that DM only: the certificate cannot be replayed in another DM or
in a community.

- The DM's host (the creator's provider, §3.1) stores one persona certificate per participant.
  `PUT /dms/{cid}/recipients/@me/persona` and `DELETE /dms/{cid}/recipients/@me/persona` set and
  clear it, with the same checks as for communities (§5.4: `fid` is the caller, scope is
  `dm:<cid>`, `issued_at` and lifetime, signature against the named ID-Cert). The
  caller may be of any server (the call carries its FSAT, §3.2).
- The Channel object of a DM has `personas`: an object from FID to PersonaCert for the
  participants that present one (empty or absent otherwise). Changes arrive as `dm.update`.
- The other side verifies the certificate itself (§2.11.4): the host's word is not trusted
  for it. It shows the persona's name and avatar for that participant, in the DM list, the
  DM header and on messages in that DM, and the root FID stays visible on the profile page. A
  certificate that does not verify is not shown.
- Message envelopes are unchanged: they are signed by the session key, as before, so
  the sender's FID and the verification states of §4.8.3 do not depend on the persona.

#### 2.11.6 Choosing the persona

When an actor has personas, a client asks which identity to use before it joins a community
(from an invite) or creates one, and before it opens a DM; the choices are the root identity
and each persona. The choice can be changed later from the community's menu and the DM's
menu (`PUT`/`DELETE`). A client does not ask an actor without personas.

The choice is carried **with** the request that creates the membership, so that no other member
ever sees the actor with the root profile first:

- `POST /invites/{code}/accept` takes an optional `{ "persona": <PersonaCert> }` for scope
  `chat:<community id>` (the ID is in the invite preview). The host checks it before it changes
  anything: a bad certificate refuses the join, uses up no invite and adds no member. The
  member is stored with the persona and the first `member.add` carries it.
- `POST /dms` takes an optional `id` (a ULID the creator picks) and `persona` for scope
  `dm:<id>`; the creator's persona is on the DM in its first `dm.create`. If the DM exists
  already the request returns it unchanged, and the client sets the persona with `PUT`.
- A community's creator is its only member until somebody is invited, so setting the persona
  right after `POST /communities` exposes nothing. A participant who is invited into a DM
  chooses after the DM exists; the DM names the participant by FID anyway.

What the persona hides, and what it cannot hide (core §8.1): other members never see the root
profile (`display_name`, `bio`, `avatar`, `banner`) or the actor's other personas where a
persona is presented. They do see the actor's `fid`: it is the key of the member in `Member`
lists and `member.add`, the author of every message and its signature, the `recipients` of a
DM, and the `fid` of the MLS credential (§4.2.4) every device of the actor presents in the
group. Roles, bans, moderation and reports apply to that `fid`, which is why it is shown on the
profile page next to the persona's name. A persona is a separate name and picture, not
anonymity. A member's `nick` (when set) takes precedence over the persona's display name in
that community (§2.6).
