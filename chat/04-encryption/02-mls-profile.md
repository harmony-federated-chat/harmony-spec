<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.2 MLS profile

#### 4.2.1 Ciphersuite

All groups MUST use `MLS_128_MLKEM768X25519_AES128GCM_SHA256_Ed25519` (`0x004F`), the hybrid
post-quantum suite of draft-ietf-mls-pq-ciphersuites: HPKE with the ML-KEM-768 + X25519 hybrid
KEM, AES-128-GCM, SHA-256 and Ed25519 signatures. Clients MUST reject key packages, welcomes and
group infos with any other ciphersuite, including `0x0001`.

Rationale: an attacker can record MLS handshakes and group state today and decrypt them with a
quantum computer later (harvest now, decrypt later). The hybrid KEM protects every epoch secret
even if one of X25519 and ML-KEM-768 is broken. The MLS handshake signatures of this suite are
Ed25519; §4.2.6 says how every identity is nevertheless hybrid. openmls supports the suite
with its libcrux provider, which builds for `wasm32-unknown-unknown` (openmls `js` feature) as the
web client needs. AES-128-GCM runs in software in WASM, which is acceptable because MLS itself only
carries handshake traffic and small key-share messages here; bulk content uses
XChaCha20-Poly1305 (§4.7) with 256-bit keys, which is not weakened by quantum computers beyond
Grover's square-root speed-up (128-bit effective).

The codepoint is **provisional**: the draft assigns `0x004F` for experimentation and IANA has not
yet assigned final values. Interoperability with other MLS implementations is not a goal of
profile v0.1. When the registry assigns values, the codepoint changes in a new profile version
and groups are recreated (there is no migration; no group of the old suite is deployed).

Implementation note: Harmony uses `openmls` 0.10 with the `openmls_libcrux_crypto` provider on all
targets. The group extension layout, the exporter and the key schedule are the suite-independent
ones of RFC 9420.

#### 4.2.2 Group configuration

| Setting | Value |
|---|---|
| Handshake messages (proposals, commits) | `PublicMessage`. The host must validate commits (§4.4.4). openmls: `PURE_PLAINTEXT_WIRE_FORMAT_POLICY` (the policy only governs handshake messages; application messages stay `PrivateMessage`). |
| Application messages | `PrivateMessage` (RFC 9420 requires this). |
| Ratchet tree | Included in every GroupInfo and Welcome (`ratchet_tree` extension). openmls: `use_ratchet_tree_extension(true)`. |
| Past epochs kept for application messages | 3 (`max_past_epochs`). |
| Sender ratchet | out-of-order tolerance 32, maximum forward distance 1000. |
| Padding of `PrivateMessage` | to a multiple of 256 bytes. openmls: `padding_size(256)`. |
| Required capabilities (group context) | credential type `0xF4A2`, extension type `0xF4A1`. |
| Proposals allowed in commits | `Add`, `Remove`, `Update` (via path), external `ExternalInit`. `PreSharedKey`, `ReInit`, `GroupContextExtensions` and custom proposals MUST NOT be used in v0.1. |

#### 4.2.3 Group context extension `harmony_group` (`0xF4A1`)

Extension type `0xF4A1` (private-use range) holds the UTF-8 JCS bytes of:

```json
{ "context": "harmony-chat.v0.group", "host": "chat.example.org",
  "kind": "scope", "community_id": "01JE7R2V...", "scope_id": "<b64u>", "channel_id": null }
```

`kind` is `scope` (community channels), `dm` (with `channel_id` set, `community_id` and
`scope_id` `null`) or `personal` (all `null`, plus `"fid": FID` naming the owner). Clients MUST
check, on creating, joining or receiving a Welcome, that this extension matches the host's group
record (§5.10) and the host they talk to. A mismatch is a security error: the client leaves the
group and does not use it.

#### 4.2.4 Credential `harmony_idcert` (`0xF4A2`)

Each device generates a dedicated Ed25519 MLS signature key pair, separate from its polyproto
identity key, and binds it to its session with a credential of type `0xF4A2` (private-use
range). The credential's content is the UTF-8 JCS bytes of the object below, encoded as an MLS
variable-length vector (`opaque<V>`, RFC 9420 §2.1.2), as openmls requires for
`Credential::new(CredentialType::Other(0xF4A2), bytes)`:

```json
{
  "context": "harmony-chat.v0.credential",
  "fid": "alice@example.org",
  "session_id": "a1b2c3",
  "cert_serial": "<uint64s serial of the session's actor ID-Cert>",
  "mls_key": "<b64u 32-byte Ed25519 public key, equal to the leaf signature_key>",
  "issued_at": 1764720000000,
  "signature": "<b64u hybrid Ed25519 + ML-DSA-87 signature, §4.2.6>"
}
```

`signature` is made with the session's polyproto identity key over the JCS of the same object
without the `signature` field.

A credential is valid if all of the following hold:

1. `cert_serial` names a valid actor ID-Cert (core §4) of the session, taken from the certificate
   store (core §9.6), whose subject FID is `fid` and whose session ID is `session_id`, issued by the
   home server of `fid`, and the home server's ID-Cert verifies it (core §9.5.1). The certificate
   is not embedded: with the ML-DSA key and signature it is about 8 KB, and every leaf of every
   group would carry it.
2. `cert` was valid at `issued_at`, and `issued_at` is not in the future (5 minutes skew).
3. `signature` verifies with the (hybrid) key in the certificate: both parts.
4. `mls_key` equals the leaf node's `signature_key`.
5. The session is not revoked (core §9.2; status via core §9.7 and the cache rules of §9.6).

The ID-Cert may later expire or be renewed or rotated (core §9.1) without invalidating the
credential, as long as the session stays active. Revocation of the session invalidates it.

Why a separate MLS key: MLS requires unique `signature_key`s within a group, and an openmls
external commit can only carry SelfRemove proposals, which a device that lost its state cannot
produce for its old leaf. With a separate key, a device that
lost its MLS state rejoins with a fresh key (§4.4.7). It also decouples identity key rotation
from MLS.

Clients MUST validate credentials for every leaf in a Welcome or external-join tree, for every
added or updated leaf in a commit, and again for all leaves when the client's certificate
cache marks a session as revoked. A commit that adds an invalid credential MUST be rejected by
clients (and is rejected by the host, §4.4.4); a leaf that becomes invalid is removed (§4.4.6).

#### 4.2.5 Key packages

A key package MUST use ciphersuite `0x004F` (about 9 KB with the credential), the device's current `harmony_idcert` credential,
capabilities listing credential type `0xF4A2` and extension type `0xF4A1`, and a lifetime of at
most 30 days and not beyond the expiry of the credential's `cert`.

Each device keeps at least 20 unused key packages on its provider (§5.10.1) and replenishes
when `mls.key_packages_low` arrives or the count falls below 20, up to 100. Each device also
uploads exactly one last-resort key package (RFC 9420 `last_resort` extension), which the
provider hands out when no other is left and does not delete. Devices replace the last-resort
package at least every 7 days.

#### 4.2.6 Hybrid signatures

Every signature in Harmony is a hybrid of Ed25519 (RFC 8032) and ML-DSA-87 (FIPS 204, security
level 5, the CNSA 2.0 parameter set): ID-Certs and ID-CSRs, key trial, challenge and gateway
identify signatures, cache validity information and invalidation notices, outer and inner envelope
signatures, report evidence and the credential of §4.2.4. A signature is valid only if **both**
parts verify; a valid Ed25519 part with an invalid or missing ML-DSA part is invalid, and the other
way round. Rationale: the project owner's decision of 2026-12-04, after the NSA advisory of
2026-12-02 that current public-key systems, possibly elliptic curves, are weakened. A forger must
break both algorithms.

- **Keys.** An identity key is an Ed25519 key and an ML-DSA-87 key from independent seeds. Its PKCS #8
  form has Harmony's algorithm identifier `1.3.6.1.3.999.1` (experimental arc) around both seeds.
- **Signature bytes.** The 64-byte Ed25519 signature followed by the 4627-byte ML-DSA-87
  signature, 4691 bytes. Wherever polyproto or this document puts a signature (`signature`,
  `cacheSignature`, hex or base64), these bytes go there; the first 64 are a plain polyproto
  Ed25519 signature. ML-DSA signs deterministically with the FIPS 204 context string
  `harmony-hybrid-sig-v1`, over the same bytes as Ed25519.
- **Certificates and CSRs** (core §4.2: "MUST use Ed25519 ... MAY use alternative algorithms").
  The subject key, the signature algorithm and the certificate signature stay Ed25519, so an
  Ed25519-only polyproto implementation parses and verifies the certificate, ignoring three
  non-critical extensions of ITU-T X.509 (2019) §9.8 that carry the second half:
  `subjectAltPublicKeyInfo` (`2.5.29.72`, the ML-DSA-87 public key, 2592 bytes),
  `altSignatureAlgorithm` (`2.5.29.73`, `id-ml-dsa-87` `2.16.840.1.101.3.4.3.19`) and
  `altSignatureValue` (`2.5.29.74`). The ML-DSA signature is made over the `TBSCertificate`
  without the `altSignatureValue` extension; the Ed25519 signature covers the whole
  `TBSCertificate`, so the ML-DSA signature cannot be removed or swapped. A Harmony peer rejects an
  ID-Cert or ID-CSR without the three extensions. The CSR does the same with the attribute
  `extensionRequest`, proving possession of both keys. A composite key and signature
  (draft-ietf-lamps-pq-composite-sigs) would make Ed25519-only peers reject the certificate, so
  it was not chosen.
- **MLS.** The MLS suite `0x004F` fixes Ed25519 signatures for leaf nodes and handshake messages, and
  openmls has no hybrid signature scheme (only pure ML-DSA suites such as
  `MLS_256_MLKEM1024_AES256GCM_SHA384_MLDSA87`, which would drop the hybrid KEM and Ed25519). The
  MLS signature key is therefore bound to the hybrid identity by the credential of §4.2.4, whose
  signature is hybrid. *Residual risk:* an attacker who can compute Ed25519 private keys from the
  public keys in leaves could forge MLS handshake messages (commits, updates) in a group the
  attacker can deliver messages to, for example a malicious host. Application messages are
  unaffected: envelopes carry hybrid signatures (§4.8). Closing the gap needs an MLS hybrid
  signature scheme; the credential, the envelope and the identity layer need no change for it.
- **Sizes.** ML-DSA-87 (public key 2592 bytes, signature 4627) was chosen over ML-DSA-65 (1952,
  3309): CNSA 2.0 and the level-5 target of the advisory call for 87, and level 65 would save 0.6 KB per
  key and 1.3 KB per signature, a fifth of the growth, at the cost of a lower security level. An actor ID-Cert grows from 0.8 KB to
  7.7 KB; a signature on an envelope, key trial or cache validity adds 4.6 KB (6.3 KB as base64,
  9.4 KB as hex); an envelope carries two (inner and outer). A key package is 9.1 KB; in a group of
  1000 devices the Welcome and the GroupInfo are 7.8 MB each and a commit adding one device is
  1.2 MB (limits in §7).

#### 4.2.7 Device approval

A home server can make a session for one of its users without the user: an administrator's
login link, a session minted in the database, a compromised identity provider. Its ID-Cert is
valid, so a certificate alone does not show that the user wants that session to read their
chats. A device therefore receives no key material (no Welcome, no GroupInfo for an external
join, no device sync, no vault key, no history share) until it is **approved**: a key the actor
already trusts has signed an approval statement for the session's identity key.

Approval statement (JSON, signed like every Harmony object, §4.2.6):

```json
{ "context": "harmony-chat.v0.device-approval", "fid": "alice@example.org",
  "kind": "device", "session_id": "s7f3a9c1", "subject_key": "<b64u ed25519 || ml-dsa-87>",
  "signer": "<b64u SHA-256 fingerprint of the signing key>", "via": "prompt",
  "issued_at": 1764720000000, "signature": "<b64u hybrid signature>" }
```

- `kind`: `root` (the actor's first device approves itself: `subject_key` is the session's
  identity key and the statement is signed by that key), `device` (a session's identity key) or
  `vault` (the vault approver key; `session_id` is `null`).
- `subject_key`: the 32-byte Ed25519 key followed by the ML-DSA-87 key (§4.2.6), as in the
  session's ID-Cert. `signer`: the fingerprint (SHA-256 over the same bytes) of the signing key.
- `via` says how the approval came about, for display only: `first_device`, `migration`,
  `prompt`, `recovery`, `passkey`, `device_flow`, `new_device_link`, `vault` or `reset`.
- `signature`: hybrid signature over the JCS of the object without `signature`.

The **vault approver key** is a hybrid key whose seeds are derived from the vault key (§4.9):
`HKDF-Expand-SHA256(VK, "harmony-chat.v0 approval ed25519", 32)` and
`HKDF-Expand-SHA256(VK, "harmony-chat.v0 approval ml-dsa", 32)`. Any holder of `VK` (an approved
device, or a device that opened the vault with the recovery code or a passkey) can sign with it;
it only counts once an approved device has approved it with a `vault` statement. A key is that of a
device or a vault approver key, never both: the provider refuses the second role (§5.10.7), and clients
never give it one. If a list has such a key all the same, it can do no more than either can, and a
revocation takes both roles away.

**Evaluation.** Given all statements of an actor (at most 500 approvals are evaluated, in the order
the provider serves them; a device named only by a later one is not approved). A statement, approval
or revocation, whose `issued_at` is more than 24 hours ahead of the reader's clock is ignored until
then, and never pinned (below):

1. The **root** is the valid `root` statement with the greatest `issued_at` (ties broken by the
   larger key fingerprint). A `root` statement by the key of the pinned root (below) counts with the
   pinned date, whatever it says: a key cannot date itself anew. No valid root: the actor has no
   approved devices.
2. Statements issued before the root are ignored.
3. The root key is an approver. Repeat until nothing changes: a `device` or `vault` statement
   whose `signer` is an approver and whose signature verifies by that approver makes its subject
   approved; an approved `device` key and an approved `vault` key are approvers.
4. A session is approved if a `device` statement (or the root) names its `session_id` with the
   identity key the member checks against (below).

**Revocation.** Ending a session does not take away what its key can sign: whoever has the key of a
lost device could still approve another one. An approver therefore signs a **revocation**, which is
served in the same list as the approvals:

```json
{ "context": "harmony-chat.v0.device-revocation", "fid": "alice@example.org",
  "root": "<b64u fingerprint of the root key it was made under>",
  "revoked": ["<b64u fingerprint of a device key or vault approver key>"],
  "keep": ["<b64u SHA-256 of a statement that stays valid>"],
  "reason": "signed_out", "signer": "<b64u SHA-256 fingerprint of the signing key>",
  "issued_at": 1764720000000, "signature": "<b64u hybrid signature>" }
```

- `revoked`: 1 to 32 keys. They approve nothing more, and are approved no more, under this root.
- `keep`: at most 500 statements that the revoked keys signed and that stay valid. A statement is
  named by the SHA-256 of its JCS without `signature`. Everything else those keys signed or will
  sign is void, whatever its `issued_at`. A client MUST list every statement of the revoked keys
  that it wants to stay: the approvals of the actor's other devices, its own among them, the
  `vault` statement in use, and earlier revocations. As far as they fit after these it SHOULD also list
  the superfluous revocations (below) whose replacement has a later date than they have: whoever
  ignores the replacement for its date needs them.
- `reason` is `signed_out` or `lost`. It and `issued_at` are for display only.
- A key MAY revoke itself (a device that signs out). A revocation never voids itself.

**Evaluation with revocations.** Revocations are counted apart from the approvals, and only if their
`signer` has a chain of approvals; revocations of another root are ignored. The root is chosen as
above; a revoked root stays the start of the tree.

1. A revocation is **in force** if it counts, or if this device pinned it (below).
2. A statement (an approval or a revocation) **counts** if a counting statement, or being the root,
   makes its `signer` an approver, its signature verifies, and every *other* revocation in force
   that revokes its `signer` lists it in `keep`.
3. A key is **approved** if a counting statement names it, or it is the root, and no revocation in
   force revokes it.

Whether a revocation is in force can depend on another one, so this is computed from both sides
until nothing changes. Start with the pinned revocations as the only ones that *surely* apply. What
counts if just the sure ones apply *possibly* counts; what counts if all possible ones apply
*surely* counts; the revocations that surely count are the sure ones of the next round. In the end
a key is approved if a statement that surely counts names it and no possible revocation revokes it.
A key that is approved only in the possible result is **disputed**: it is not approved. Two devices
that revoke each other, and nobody can tell who was first, are both disputed. The result depends
neither on the order of the statements nor on their dates.

*Superfluous revocations.* A revocation A that is surely in force is **superfluous** if another one, B,
is surely in force, too, and

- B has the same `signer`,
- B revokes at least every key that A revokes, and
- every statement that B lists in `keep` is listed in A's `keep` as well, or is known to the reader and
  signed by a key that A does not revoke.

As long as B applies, A changes nothing. So the approved and the disputed keys are the same with A and
without it, and this only decides what is kept (next paragraph). If two make each other superfluous, the
one that is pinned stays, otherwise the one with the greater SHA-256 (as in `keep`, compared byte by
byte). A statement of another signer never makes one superfluous, since that signer's power can be taken
away by itself. Nor does one that is not surely in force.

A reader still pins a superfluous A while every B that makes it superfluous is dated after the reader's
clock and after A. If the clock goes back (by less than 24 hours), such a B can be too far ahead again and
is ignored, and the server may leave out A by then: the effect of A must not be lost with it. Such an A
says nothing more, so it needs no place among those kept below, and is dropped at the next evaluation
after the date of B. If more than 50 of one signer wait like that, every key of the actor is disputed.
This is **not** remembered: it is worked out anew at every evaluation, and ends when enough of the dates
have passed. Of more than 50 a reader need not pin those it had not pinned before; it does not give up
those it had (it MAY from 500 of a signer on).

So within these limits readers whose clocks agree come to the same result, in whatever order the
statements reached them. It can differ for a reader whose clock goes back, or is behind the date of B, if
A was never served to it, did not fit into its pins, or is void for it: when the signer of A and B is
revoked by a statement that does not list A in `keep`.

*Limits.* A reader checks the signatures of at most 500 served revocations; the first one of every
`signer` comes before the second one of any. Of those that are surely in force and not superfluous it
**keeps** all it kept before, then the first one of every signer (of at most 500 signers), then others,
up to 25 of a signer and 50 besides the first ones. What makes a kept one superfluous takes its place: it
is kept before any other new one. A revocation that does not fit is never ignored, since it may be
the one that takes a thief's power away: **every** key of the actor is disputed

- while more is served than is checked, and
- while a signer is **overfull**: one of its revocations was in force and did not fit. That is
  remembered with the pins, also if the revocation is not served any more. It ends with a new root;
  when a kept revocation revokes the signer and lists nothing in `keep` that the reader does not have;
  or when the signer's approval is served and is void.

So one stolen key can stop messages, by name, but cannot keep out the first revocation by another
device, and that one ends it. Whoever signs a revocation lists in `keep` only what fits.

Honest use does not reach the limits: a client that signs a revocation SHOULD name the keys of its own
earlier ones again, with what they keep, those with the fewest keys first and as many as fit into 32 keys
and 500 kept statements. That makes the earlier ones superfluous, also those of an actor who is at the
limit already. The provider still serves all of them. A reader that does not know superfluous
revocations keeps each one, and so may find a signer overfull and all keys disputed; it never approves
more than others do.

**Verification by members.** A member MUST check approval for every leaf that its group gains:
key packages it adds (reconciliation, §4.4.3), `Add` proposals and the leaf of an external
commit (§4.4.5) of others. The leaf's credential is validated as in §4.2.4; the identity key is
the public key of the credential's `cert`; the session must be approved with exactly that key.
If not, the member skips the device (it adds the rest of the lease) or **refuses** the commit:

- It stays at its epoch, sends no content and no application message in the group, and tells the
  user which device of whom is the reason. It MUST NOT resync (§4.4.7) into a tree that holds the
  device: that would let it in.
- It tries again: when the device is approved, the commit is processed; when every leaf of the
  current GroupInfo is approved, the member joins by external commit (`kind: "resync"`).
- If all members refused, none is at the group's epoch to remove the device. A member that gets a
  lease (§4.4.3) that removes the refused device MAY therefore join with the device inside, held
  as below, to commit the removal.

A certificate or an approval that is not there yet is *pending*, not refused: the member tries
again and never skips the check.

A member MUST also check **every leaf** of a tree it did not see being built, that of a Welcome
or a GroupInfo. If one is not approved, it MAY join, but the group is **held**: it sends nothing
in it (commits excepted) until each such device is approved or gone. This is needed when an actor
started fresh (below) and is alone in a group with their old devices. Leaves in a group are not
checked again at later epochs, except as below. A device therefore remembers the fingerprint of the
identity key of each leaf it accepted.

A held group sends no content, no application messages and no media: a running call in it stops
sending and the client says why, and goes on when the hold ends. A group is also held while a leaf
belongs to a person who may not be in it at all, approved or not: in a DM's group someone who is
not in the DM (§4.3.9), in a community's group someone who is not a member (§4.3.10). In the
personal group the messages with keys for an actor's own devices also wait while one of its leaves,
the device's own included, is revoked.

An update path replaces the keys of a leaf, not its owner: a commit whose update path changes the
FID, the session or the identity key of the committer's leaf is invalid.

A device accepts a leaf without approval, by name, in two cases only: it was in one of the
device's groups when the device first ran a version with these checks, or its actor has no root
(trust on first use, as for a root). Both count only while this device has **never seen a root of
the actor**. When it sees the first one, it forgets what it accepted for the actor and checks the
actor's leaves in all its groups again; one that is not approved holds the group. A device does the
same check once after an update that changes these rules, and whenever it accepts a newer root or a
new revocation of the actor. That check needs only the statements and the remembered fingerprint,
so a server that withholds a certificate cannot prevent it. If no fingerprint was remembered (a group
from before this rule) the certificate is needed; when it is not there after 60 seconds the client
names the person whose device cannot be checked, and the group stays held. Neither case counts for the personal
group's messages (§4.3.7).

Members **pin** the root of each actor they have checked (its fingerprint and `issued_at`), and with
it the revocations they keep (above) and the overfull signers. Only what the provider served is
pinned, never what came by message (below). A pinned root or revocation that is dated more than 24
hours ahead, from an older version, is dropped. Every evaluation uses the pinned ones,
also for a DM request key (§4.3.8) and for the actor's own devices:

- A pinned revocation is in force from the start, even if the provider no longer serves it. Members
  so keep the first revocation they accept; a later statement of the revoked key cannot undo it.
- A newer root clears the pinned revocations and the overfull signers. They belong to the old root.
  The date of the first root and the devices that were approved stay, for messages from before (§4.8.3).
- A root that is *older* than the pinned one is refused: a provider cannot roll an actor back
  to devices it had reset.
- An answer **without a root** for an actor whose root was pinned is refused as well. A device that
  has seen a root of its own actor treats such an answer as "waiting for approval" and MUST NOT
  publish a root by itself again.
- A root that is *newer* is accepted as a **reset** and recorded; clients show "alice@… signed
  out all her devices and started fresh" in the contact's DMs and profile (like a safety number
  change). The actor's own devices that are no longer approved show the waiting screen.

**Host.** The provider evaluates the statements of its actors and marks devices approved; a
host asks the provider of a foreign actor (`GET /approvals/{fid}`, §5.10.7) when the device
appears, again at most every 10 seconds while it is unapproved and active, every 10 minutes while
an approved one is active, and when a certificate of the actor is invalidated. If
the provider does not answer, nothing changes. A host keeps the revocations it accepted and pins them
like a member does, with the same limits and the overfull signers; it ignores statements dated more
than 24 hours ahead of its clock and an answer with an older root. Only
approved devices are in `D(g)` (§4.3.3): unapproved devices get no reconcile lease that adds them, no
GroupInfo, and their key packages are not handed out. This check does not bind keys (a provider
could make a certificate with another key for an approved session); members do that.

**Getting approved.**

- *First device.* A device of an actor without a root publishes a `root` statement
  (`via: first_device`).
- *Another device approves.* An approved device shows "New sign-in on <client_hint> — approve?"
  for each unapproved session (`device.add`, §6.3.4), with the time and how it signed in. These
  **labels** (`client_hint`, `sign_in_method`, `approver_session`, `signed_in_at`) come from the
  provider, which can give a session it made itself the same labels as the user's; they are
  informational only and MUST NOT approve anything by themselves. An approval is bound to the
  device the user means by a **comparison code** or a **link proof** (below). On "Approve" the
  devices compare codes; only when the user confirms that they match does the approving device
  sign a `device` statement for the key the code was computed over (`via: prompt`, or
  `device_flow` / `new_device_link` if that is how the session signed in). Publishing it is a
  sensitive action (core §6.6), except when the provider's own records show that the session
  signed in by a device flow or new-device link of the caller's session.
- *Comparison code.* The waiting device picks a random 32-byte nonce `n` and publishes
  `commitment = SHA-256("harmony-chat.v0 pairing commit" || n)` (`POST /me/approvals/request`,
  §5.10.7; again after each round). The approving device reads it, resolves the key `K` of the
  session's newest valid ID-Cert, picks its own nonce `a` and sends it (`POST
  /me/approvals/verify`, stage `nonce`). The waiting device reveals `n` (stage `reveal`); the
  approver checks it against the commitment. Both show the code: the first 8 bytes, big-endian,
  modulo 10^6, as six digits, of `SHA-256("harmony-chat.v0 pairing code" || L(fid) ||
  L(session_id) || L(K) || L(n) || L(a))`, where `L(x)` is `x` prefixed by its 32-bit
  big-endian length and `K` is encoded as `subject_key`. Because `n` is committed before `a` is
  known and `a` is sent before `n` is revealed, nobody in between can choose nonces that make
  another key show the same code. A waiting device answers at most 3 rounds per run.
- *Link proof.* A device that makes a new-device link adds a random 32-byte secret `t` to the
  link's fragment (`#harmony-pair=<b64u t>`); browsers do not send fragments, and servers never
  store them. The new device is given the link in Harmony (pasted, or opened by the app), opens
  the link without its fragment, and once signed in publishes `link_proof = HMAC-SHA256(t,
  "harmony-chat.v0 pairing link" || L(fid) || L(session_id) || L(K))` with its commitment. The
  device that made the link, within 20 minutes and once, checks the proof against the key `K` of
  the session's certificate and approves that key without a prompt (`via: new_device_link`). A
  link opened only in a browser, or a code typed in, carries no secret: the comparison code is
  used then.
- *Recovery.* A device with no approved device to ask opens the vault with the recovery code or
  a passkey (§4.9.2) and approves itself with the vault approver key (`via: recovery` or
  `passkey`). This requires an earlier `vault` statement.
- *Starting fresh.* With neither, the user can make the device a new root (`via: reset`,
  `reset: true`, a sensitive action). The actor's other devices are no longer approved, members
  record a reset, and history is only what the vault or other members can give. The new root is dated
  now, or 1 ms after the last known root (the pinned and the served one) if that is later; a root
  dated more than 24 hours ahead is no known root. It needs another key than the known root has, that
  of a new sign-in: with the same key everything revoked and disputed under it would go on (only if the
  provider lost the statements and nothing was revoked may the same key make a root again). A device
  that is served only a root it ignores waits for approval; it does not publish a first root.

**Getting a revocation to others.** A provider can withhold a revocation from those who have not
pinned it. Therefore the device that signed one sends it, once the provider has stored it, as a
`revocation` application message (§4.6.5) once to every group it is in, also to a held one, since it
is public. It stores the revocation before it sends the request, and tells the groups once the
provider's list has it, also after a restart or if the answer was lost. A member that processes a
commit removing a device fetches the statements of that device's actor again, if the actor still has a
leaf in one of its groups; otherwise it only drops its copy, and fetches them when the actor is back.

So that the provider is not asked by a whole group at the same moment, a member waits before it asks,
after such a commit and in step 3 below: a time by chance between 0 and 20 ms for each member of the
group, at most 60 s. After a commit 3 s are added, as the statement is stored after the session ended.
After a commit the wait by chance is left out if a removed device still has a leaf in a group of another
host, which may not know of it: then the member asks after the 3 s. After a message, nothing that goes on
in a group is a reason to ask earlier, and neither is the message itself: it is judged by the copy of the
statements that the member has, or without one. Until then the groups concerned are held (step 2). The member
asks at once if the user wants to send something or is in a call that is held, or if it needs the
statements for anything but another look at the members it has.

Such a message proves that the key of an approved device signed it, not that the provider accepted
it: a thief can send one, too. It carries the approvals from the root to its signer. A receiver:

1. ignores it if it is malformed, dated too far ahead, not under the root it pinned for the actor, not
   signed by the end of that chain, pinned or served already, or if it takes no approval away. The
   approvals in it approve nobody.
2. otherwise MUST NOT pin it, but treats as disputed the keys that would not be approved if it were in
   force, and looks at the actor's devices in all its groups again. What is surely in force from the
   provider goes before it: by a revoked signer it means nothing.
3. asks the provider for the statements again. An answer to a question asked before the message is not
   used. With the answer only what the provider serves counts, and what was disputed for the message
   alone no longer is.

If the answer does not have a statement of the message, its signer (of the first such statement in the
chain) is **caught**: the receiver ignores what that key adds in later messages under this root. A
thief alone so causes one pause, until the provider has answered. One exception: if an approval in the
message that the provider served to this receiver before is missing in the answer, the provider hides
something, and the keys stay disputed until it is served again or there is a new root.

A receiver keeps at most 16 such revocations of an actor and 4 of a signer. With more, every key of
the actor is disputed until the answer, and further ones are ignored until then.

**Signing out.** A device that signs out revokes itself and keeps all it approved. Signing out another
device revokes its key; if the user says it is lost, stolen or not theirs, the backup key is
replaced as well (§4.9.4).

- *This device.* The client gives the statement 3 seconds, then it ends the session without. The
  provider ends the session with the statement, so nothing can be sent after it.
- *Another device the user still has.* The client ends the session first and then sends the
  statement, which so needs no step-up (§5.10.7). If the statement fails, the client keeps that it
  owes it and tries again when it connects the next time, unless the session goes on after all. That
  also holds if the provider answers `LIMIT_REACHED`; the client does not repeat the request at once.
- *A lost device.* The client shows the devices that were approved through it, also with a backup key
  or by a device let in that way, and revokes those the user does not know. The device at hand always
  stays. The statement goes first, with the step-up, and ends the sessions. The same
  request replaces the backup key (§4.9.4). If the statement cannot be stored, for whatever reason but
  a missing confirmation, the client ends the sessions all the same, says that the keys still count, the
  backup key among them, and owes the statement as after a sign-out.
- *A device that is not approved* can sign no revocation (§4.2.7). It ends the sessions all the same,
  says that their keys still count, and owes the statement until it is approved itself, also the one
  for a lost device. It then sends it as after a sign-out, which leaves the backup key: the client says
  that the lost device may still know that key until it has been replaced (§4.9.4).
- *Other hosts.* The client retires the device on every host (§5.10.6), so that they remove it
  before members ask why it is still there.

A client signs no revocation for a provider that does not say that it takes them (`revocations`,
§5.10.7). It then ends the session as before, says so, and after a loss offers to start fresh. A loss
at such a provider still ends the session of every device that was approved through the lost one and
that the user does not know, as the client told the user it would, though no key is taken away. If
one of those sessions could not be ended, the client names the device.

**When a client deletes its keys.** At the user's own sign-out it deletes the session's keys at once,
before it asks the provider and also if the provider does not answer. If the session ended in another
way, it deletes them only after the provider has said twice, at least 30 s apart, that the session is
over: an authenticated request was answered `401` with the error body of core. A restart may lie
between the two; an answer that the session goes on starts the count again. No answer, an error of a
proxy and a certificate that has lapsed by the client's own clock do not count; they are at most a
reason to ask. Until then the client shows that it is signed out and keeps the keys. It may delete them
at once if a valid statement of an approved device of the user revokes the session. A client that is
still running MUST NOT write the deleted keys back. This protects from mistakes, not from a provider
that lies on purpose: that one can end the session anyway.

A client owes a statement only as long as it keeps its own keys. One that signs out, or whose
session ends, deletes them and with them what it owed; before the user's own sign-out it warns of
that. So an approved device also looks once, the first time it is able to, at every other approved
session, with the check for ended ones below, and revokes the keys of those that have ended. It asks
the user nothing for that. At a provider that takes no revocations it does not look.

Any revocation but that of the device itself also names the keys of approved sessions that ended
without one. A session has ended if the provider does not list it any more (core §6.4.1) and
invalidated its last certificate. One that is offline, or whose certificate has only expired, has
not: it MUST NOT be named. The certificates are asked for at the time of the approval (core §9.6), and
then at the end of each, since an old certificate is also invalidated when a new key replaces it.
The last look is at the provider's present, without a time: the new certificate is valid from the very
second the old one ends, and clocks differ. The user does not wait long for that: what could not be told
in time is remembered and looked at again later, also after a restart, and the keys of those that turn
out to have ended are revoked then.

A device that was signed out can still read its actor's statements, which are public, and show which
session revoked it and when.

**Migration.** Devices that existed before approvals are kept in the groups they are in (the
provider marks them `legacy`) but added to no new group. The first upgraded device of an actor
without a root publishes a root (`via: migration`) and a `device` statement for every other
device of the actor that was in its personal group (§4.3.7) before it was upgraded, whose keys it
validates as for any leaf. It does so once: never after it has seen a root of its actor. Legacy
devices outside the personal group wait for approval like new ones; once the actor has an approved
device, the host has them removed from the groups they were kept in.
