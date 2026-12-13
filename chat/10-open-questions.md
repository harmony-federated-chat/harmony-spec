<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 10. Open questions

Each question lists the recommended answer, which this draft already assumes unless noted.

**Q1. Namespace URI.** The project has no domain yet. *Recommendation:* keep the short name
`harmony-chat` for paths and gateway `n`; when the project registers its domain, declare the
full namespace as `https://<project domain>/chat` in v0.2. Paths do not change.

**Q2. Recovery code when PRF is unavailable** (already open in the plan). *Recommendation:* do
not show a recovery code during onboarding. Rely on device sync and the passkey PRF wrapper, and
nudge users to add a second device. Offer "Create a recovery code" in settings (opt-in), and
show it as a one-time card only when an actor has exactly one device, no PRF wrapper, and has
used Harmony for 7 days. This keeps onboarding free of key material while giving single-device
users a way out.

**Q3. Which passkey evaluates PRF.** Pocket ID, not Harmony, is the WebAuthn relying party for
login. PRF works for a passkey only on origins within its RP ID. *Recommendation:* in the
default deployment, serve Pocket ID on a subdomain and configure its RP ID as the shared
registrable domain if Pocket ID allows it (verify in D1), so that the login passkey can also
unlock the vault from Harmony's origin. Otherwise the client registers a second, Harmony-only
passkey with PRF during onboarding (one extra system prompt). Native desktop clients on Linux
have no platform passkey API; they use device sync and fall back to opening the web client for
the PRF step.

**Q4. Cleartext mention hints.** The host sees who is mentioned. *Recommendation:* keep them;
mention badges and notifications for offline users are core to the Discord-like experience, and
the host already sees who talks in which channel.

**Q5. Plaintext community structure.** Community, channel and role names and topics are
plaintext. *Recommendation:* keep for v0.1 (invite previews and server-side permission checks
need much of it); consider encrypting channel topics and DM group names in v0.2 with a
scope-derived key.

**Q6. Keeper hosting.** *Recommendation:* an opt-in "Keep history available" toggle on any
desktop device, plus a headless `harmony-keeper` binary; never run a keeper inside or next to
the server by default (§4.6.6). Document that a keeper on the host's machine removes the
protection against that host.

**Q7. History for members without `READ_MESSAGE_HISTORY` who were offline.** *Recommendation:*
they see messages sent since they joined, even if they were offline (they are added by
reconciliation with key packages, or receive shares for epochs after `joined_at`). The
history rule (§3.4) is about time of joining, not time of being online. This draft assumes
that (§4.6.3).

**Q8. Moving a community to another host.** *Recommendation:* defer to v0.2: export the
community structure and envelopes signed by the owner, import on the new host, and let members'
clients re-join groups by external commit. History keys stay valid because content is not
re-encrypted. *Superseded 2026-12-13 by §8.7; the decisions are recorded in §8.12.*

**Q9. Leaving with MLS SelfRemove.** openmls supports it (`leave_group_via_self_remove`).
*Recommendation:* not in v0.1; host-driven reconciliation already removes leavers and avoids a
dependency on a draft extension. Revisit when SelfRemove is an RFC.

**Q10. Post-quantum.** Decided 2026-12-04: the hybrid ML-KEM-768 + X25519 suite `0x004F` is
mandatory (§4.2.1; its codepoint is provisional until IANA assigns one), and every signature is a
hybrid Ed25519 + ML-DSA-87 signature (§4.2.6). *Open:* MLS handshake signatures stay plain
Ed25519 until a hybrid signature scheme exists for MLS (§4.2.6, residual risk).

**Q11. Large communities.** Membership in one scope group grows with members × devices.
*Recommendation:* cap at 10 000 members in v0.1 and measure commit, GroupInfo and external join
cost with openmls at 20 000 leaves before raising it. If too slow, split the @everyone scope by
member hash into several groups sharing one channel (a later, compatible change: messages name
their group).

**Q12. `degradedContinuity` content.** *Closed 2026-12-13 (Henrik):* hosts accept messages from
availability-profile sessions as `degradedContinuity` and resolve them by core §11.4; such content
is not passed to other hosts until resolved (§4.8.1, §9.3), except in a community move, where it
moves still marked and the new host resolves it (§8.7.3, narrowed 2026-12-13). Residual risk, until core closes its
open TODO in §11.1: a host could falsely claim that an actor's home server is unreachable. The
damage is bounded: sending needs the key trial (only the actor's device can send), the content
stays visibly unverified, and revoked certificates are caught on resolution.

**Q13. Host-enforced history permission.** Members of a scope could in principle share keys
with each other outside the host's rules. *Recommendation:* accept; a member can always copy
plaintext anyway.

### 10.1 Decisions (2026-12-03)

The project owner decided the questions above as recommended, with these additions:

- Trust model (Q-none, §4 threat model): no manual device verification. Clients show "new login"
  notices to the actor's own devices and a "joined" system entry in channels when a member joins.
- Federation controls: a community has a federation policy (`open`, `blocklist`, or `allowlist` of
  server domains) that limits which servers' actors may join; a host also has a server-wide
  allow/blocklist that takes precedence. To be specified in v0.2 of this document together with M5;
  v0.1 implementations MUST reserve a `federation_policy` field on communities.
- Invites: accepting a community invite without an account starts account signup on the host
  (on by default, host setting `allow_invite_signups`).
- Post-quantum (Q10, 2026-12-04): the hybrid ML-KEM suite is mandatory. Later the same day the
  project owner extended this to signatures, after the NSA's advisory of 2026-12-02 on weakened
  current systems that may include elliptic curves: Ed25519 alone is no longer treated as safe, so
  every Harmony signature is Ed25519 + ML-DSA-87, valid only if both verify (§4.2.6). Transport
  TLS prefers X25519MLKEM768 on every native connection; browsers and Caddy negotiate it too.
- Keeper (Q6), history for offline members (Q7), size cap (Q11), plaintext structure (Q5),
  mention hints (Q4) and recovery code (Q2): as recommended.
- Threads, forums and announcements (2026-12-07, §2.18): deferred are forum tags and tag
  filters, private threads (a thread shares its channel's MLS group, so everyone who can view the
  channel can read it), thread member lists and per-thread notification settings, following and
  cross-posting announcement channels into other communities, threads in DMs, and server-side
  auto-archive events (hosts archive lazily).
