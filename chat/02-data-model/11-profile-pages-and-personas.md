<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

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
provider (§5.12), with the hash of the picture (§2.11.8); the provider checks that they exist when the
persona is created or changed.

When the user edits a persona, the client signs a new certificate with the new profile for
every community and DM in which the persona is presented and puts it there (§5.4, §5.6). The
old certificate stays valid until it expires; hosts keep only the latest.

#### 2.11.4 Persona certificates (v0.2)

The certificate statement of §2.6 changes as follows:

- `profile` carries `display_name`, `bio`, `avatar` and `banner` (every field a persona has). The
  two pictures SHOULD be references with a hash (§2.11.8). One without a hash is still valid, and
  the picture then counts as unsigned.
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

#### 2.11.7 Signed profiles (v0.2)

The plain fields of a root profile are the word of the actor's provider. So that a reader can tell
that a profile is the actor's own, the actor's client signs it. This proves which account a profile
belongs to, not who the person is: anybody can use the same name and picture.

**Object.** `SignedProfile` is `{ "statement": {...}, "signature": b64u }`. The signature is made
with the identity key of the session over the canonical JSON of the statement, like that of a
persona certificate (§2.11.4):

```json
{ "context": "harmony-chat.v0.profile", "fid": "alice@example.org",
  "session_id": "a1b2c3", "cert_serial": "1234",
  "version": 1766800000000, "issued_at": 1766800000,
  "profile": { "display_name": "Alice", "bio": null,
               "avatar": "01JE....hash", "banner": null } }
```

- `context` separates it from everything else the key signs.
- `profile` has all four fields, with the limits of §2.11.1. `null` says that the actor has none.
  A picture MUST be a reference with a hash (§2.11.8).
- `version` rises with every change. A client uses the larger of its clock in milliseconds and the
  highest version it knows plus one. So a device that knows no earlier version still picks a higher
  one, and no server has to be asked.
- `issued_at` is the time of signing in seconds. A statement is only valid if
  `version <= (issued_at + 300) * 1000`, so that a signer who dates it back cannot give it a high
  version either. If the client's clock is so far behind another device's that the version does not
  fit, it raises `issued_at` to the lowest value with which it does.
- `issued_at` may be at most 5 minutes in the future, for the provider or a reader.
- The object is at most 16 KiB.

**Unknown fields.** The signature is checked over the canonical JSON of the statement as it was
received, and servers store and pass on the statement as it is. A reader ignores fields it does not
know. Later additions to what a profile says go into `profile`; other new fields of the statement
only describe that one statement. A client that signs a new version copies the fields of `profile` it
does not know, unchanged, from the actor's newest signed profile, unless the device that
signed that one is not in good standing now ("After a revocation" below).

`bot`, `created_at`, presence and custom status are not covered.

**Writing.** `PUT /me/profile` (§5.2) stores a signed profile. The provider checks the caller, the
limits, that the pictures exist, the time, and the signature against a certificate that is valid now
and not revoked (as for an envelope, §4.8.1), and that `version` is higher than that of every signed
profile it had of this actor (otherwise `STALE_PROFILE`, with that highest version as
`details.version`). It sets the plain fields from it, so
older clients see the same. `PATCH /me/profile` still works, for older clients and bots: if it
changes a field, the provider drops `signed`, since it is not the current profile any more, and
remembers its version.

**Reading.** A reader gets the profile from the actor's provider and checks `signed` itself: `fid` is
the actor it asked for; the signature, certificate and session as for a persona certificate (valid at
`issued_at`, session not revoked by then); the device was approved, as for a message (§4.8.3), except
that a date before the actor's root, or an actor without a root, does not stand in for an approval:
`issued_at` is the signer's word, so a provider could plant a device and date its profile back. For
the same reason there is no grace for clocks after a device revocation (nor for the second in which it
was made), and an approval only counts
if the reader asked for the approvals after it got the statement, or after `issued_at` by more than
the clocks may differ (5 minutes): a copy from before could lack the revocation of the signer; and
the time and version. For each actor it stores the newest statement it verified. The result is one of:

| State | When | What is shown |
|---|---|---|
| verified | everything holds | the fields of the statement, not the plain ones |
| unsigned | no `signed` | the plain fields; whether they are marked as not signed: see below |
| invalid | `signed` is malformed, of another actor, or a check of its signer fails | none of the fields: the FID, and that the profile is not right |
| unchecked | the certificates or approvals could not be fetched yet, no approval of the device is known for that time, or `issued_at` is still in the future | the stored statement if there is one, still as verified, and that the present one could not be checked; else as for unsigned; checked again later |

**Older copies.** If a valid `signed` has a lower version than the stored statement, or the same
version and another content, the reader keeps the stored one. The profile is verified, and the
client MAY say that the provider serves an older copy (`outdated`). That is no error of the actor's:
the copy may have been on its way for long, or the server restored from a backup. Before it keeps
the stored statement, the reader judges the signer's device approval again; if a device revocation
that is in force names the signer's key and its own `issued_at` is not after the statement's, the
reader drops it and takes the served one. Nothing else is a reason to drop it, neither an end of the
certificate or session nor a missing approval: that is the provider's word alone, which could date
the end back or leave the approval out to make room for an older profile. The stored one is then
still shown, as `outdated`. A reader that has no stored statement cannot notice that a copy is old.

A client MUST show that the present profile could not be checked also where the stored statement is
shown as verified: else a provider that sends no certificates or approvals could keep a reader on an
old profile, unnoticed and without end.

A profile that was signed before and has no signature now is unsigned, and a client SHOULD say
that it was signed before. It is not an error, as an older client of the actor may have changed it.
A client MAY leave out any mark on a profile that it has never known to be signed: while signed
profiles are new, most are so.

When a verified statement has no `display_name` and the provider gives the name of the account
(`name_from_account`), the reader MAY show that name, as an unsigned one.

**Signer lost or expired.** A profile stays valid when the certificate runs out or is renewed, and
when the session is signed out or revoked after `issued_at`, as messages do. The provider takes no
profile from a revoked session. But whoever has the key of a revoked device can still date a profile
back to before the revocation, and a dishonest server can serve it. So a client that revoked one of
the actor's devices, or finds that the current profile was signed by a revoked one, signs again,
with the highest version its `issued_at` allows: nothing dated before the revocation can then
outrank it. It does so by itself where a device in good standing signed the current profile, and
only with values it may sign (below). Values that the revoked device signed need the user's word
first (below).

**Several devices.** The provider keeps the highest version. A client that gets `STALE_PROFILE` reads
the profile again, checks it, applies only the fields its user changed, and signs that with a version
above `details.version`. It ignores a `details.version` that a statement of now cannot follow.

**What a client signs.** Never a value only because the provider sent it. A field may be signed when

1. the user set it on this device,
2. it is in the actor's own signed profile, which this device verified or made, and whose signer is
   neither revoked nor without an approval now, by the certificates or the device approvals, or
3. it was shown to the user as their own, in this client, with this value, and its last signature is
   not from a device that is revoked or not approved now, or that cannot be checked any more.

**After a revocation.** Whoever had the revoked device may have changed the profile, and the user
may not have noticed. So a client does not sign the values of a profile that such a device signed
last for having shown them. It shows them to the user with the question whether they are right, and
signs when the user confirms them, or sets them anew, on this device. An edit speaks only for the
fields it names; while values of the others wait for an answer, it goes out with `PATCH`. The answer
is for the values that were shown, not for others that come meanwhile. This also holds when the
statement of the revoked device is invalid because of its date, and when only its plain values are
left, after a `PATCH`: the client remembers the statement for that. If it has no other statement of
the actor, it shows the user the values of the invalid one with the question, not an empty profile.
Other readers see it as invalid.

If the statement has any value, the question includes its fields without one, as fields that the
device may have cleared. Fields of `profile` that the client does not know are left out of the new
statement: nobody can be asked about them. A statement whose signer cannot be checked when an edit
goes out with `PATCH` is remembered and asked about in the same way, until its signer turns out to
be in good standing.

The same goes for a field without a value that the actor's newest signed profile has: the provider alone
cannot clear it. If a field has none of these, the client does not sign, and sends changes with `PATCH`.
An existing profile is therefore signed without a question once all its values were on screen (for most
people the name and picture of the account panel, right after the start; with a bio or banner, when
their own profile or its settings are open). A profile without any value is not signed by itself.
A picture counts as shown when its bytes, as served, were given to the user interface to show.
The name of the account (`name_from_account`) is never signed: it would stop following the account. The
statement then has `display_name: null`. A user who wants it signed sets it as display name.
A device that is not approved yet does not sign.

If the provider serves an older or a broken signed profile to the actor's own device, that device
puts the newest one it knows back, by signing the same fields with a higher version.

**Known limits.**

- A reader that meets an actor for the first time trusts the root and the device approvals that the
  provider serves, as everywhere (§4.2.7): a provider can invent them, with a profile, or keep back
  the newest profile or a revocation. It cannot do that unnoticed to readers that know more.
- When the provider's own certificate is replaced, the actor certificates from before no longer
  verify. Profiles signed with them are unchecked until a client signs again, which it does only with
  the next change, and it asks about the values that this change leaves.
- If another device of the actor signed the profile again before the revocation, with a change of its
  own, the values of the revoked device are among those it signed, and nobody is asked about them.
- An answer for only some of the fields goes out with `PATCH`, which drops the signature. A device of
  the actor that did not see the statement before then has nothing to ask about, and signs the rest
  once it was shown. So an application SHOULD ask for all open fields in one step.
- Two devices that change the profile in the same moment may both succeed; the higher version stays,
  without the other's change.

**Copies.** Hosts of communities and DMs keep no copy of a root profile: `Member` has none, and
readers ask the provider. Names in invites, message requests and notifications are unsigned hints; a
client that shows a person's profile takes it from the provider and checks it. A host that relays a
`SignedProfile` passes it on unchanged, and a reader checks it the same way.

**Moving.** The statement names the full FID, so a profile that moved to another account (§8) is
unsigned there until a client signs it again.

#### 2.11.8 Picture references with a hash (v0.2)

`<image id>.<hash>`, where the hash is the first 27 bytes of the SHA-256 of the image exactly as
`GET /images/{id}` serves it, in unpadded base64url (36 characters). The reference has 63 characters,
so it fits where an image id does, in persona certificates too: older clients and hosts take it for an
id, and nothing about the certificate changes for them.

- The provider serves an image in one size, and its bytes never change, so one hash covers it.
- A reader MUST check the bytes against the hash, and shows no picture if they do not fit.
- The provider re-encodes an upload (§5.12), so the client reads the stored image back after the
  upload and hashes that. As the provider could have stored another picture, the client shows the user
  the bytes that were read back, not the local file, before it signs their hash.
- An older reader asks for `/images/<reference>`. A provider answers it like `/images/<image id>`.
- An existing persona gets the hash when its picture was shown to its owner, with the next certificate.
