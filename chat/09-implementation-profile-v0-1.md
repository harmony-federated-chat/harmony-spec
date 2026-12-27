<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 9. Implementation profile v0.1

### 9.1 Required

- Communities: create (on the provider or, where its policy allows, on another host), edit, delete,
  ownership transfer; default role, category and channel; the host's creation policy (§3.1).
- Channels: `category` and `text`; create, edit, delete, reorder; overwrites with category
  inheritance.
- Roles and all permission bits 0–16 and 31 with the resolution of §2.5; hierarchy rules.
- Members: list, nickname, role assignment, kick, ban, unban, leave.
- Invites: create, preview, accept, revoke; invite URL handled by the web client.
- DMs and group DMs, inbox items, blocks.
- DM message requests (v0.2, §3.3.1): request key, sealed first message, accept, ignore, block and report, delivery rules and settings, rate limits.
- Messages: send, edit, delete, reply, reactions (Unicode emoji), attachments with thumbnails,
  mentions (users, roles, everyone) with mention counts.
- Typing, presence (with `focus`), read state.
- Visible read receipts with the one-way opt-out (v0.2, §2.10.1).
- Profiles (display name, avatar).
- (v0.2) Profile bio and banner, community banner, profile pages, persona profiles, persona
  expiry, personas in DMs (§2.11).
- (v0.2) Signed profiles and picture hashes (§2.11.7, §2.11.8).
- E2EE per §4 in full: credentials, key packages with last resort, scope groups, DM groups,
  personal group, leases and reconciliation, external joins and resync, periodic update,
  history keys with requests and shares, keeper flag on devices, device sync.
- Vault with PRF wrappers where the platform supports PRF; device sync otherwise.
- Verification states and the pending states of §4.10.
- Reports with verifiable evidence; moderator list and resolve.
- (v0.2) Audit log (§2.12), slow mode (§2.13), member timeouts (§2.14) and auto-moderation (§2.15): host rules and encrypted content rules, with the clients' enforcement.
- (v0.2) Attachment storage quota per actor per host, listing and deleting one's own uploads, `attachment.delete`, and deleting replaced public images (§5.11.1, §5.11.2, §5.12).
- Gateway per §6, including resume behaviour.
- Limits of §7, enforced by the server.
- Federation: members, DMs and invites across servers with FSATs (requires milestone M5; before
  M5 everything works on one server).

Profile restrictions: the provider is always the actor's home server; the host of a new
community is the creator's home server.

### 9.2 Deferred

| Feature | Reserved now | Planned |
|---|---|---|
| Voice, video, screen share | channel type `voice`, bits 18–23 | specified in the separate [harmony-voice](../harmony-voice.md) extension v0.1 (task V1); media keys from the MLS exporter (SFrame) |
| Announcement channels and following | channel type `announcement` | later |
| Threads, forums | | later |
| Pins, custom emoji, stickers | custom emoji body shape | later |
| Audit log | bit 17 | specified in v0.2 (§2.12) |
| Rich embeds beyond link previews; recipient-side previews | | not planned (privacy) |
| Message search | | client-side over decrypted local store; no server search |
| Slow mode, auto-moderation | | specified in v0.2 (§2.13, §2.15) |
| Webhooks, bot slash commands | | later |
| Push notifications (Web Push, mobile) | | later; payloads carry no content, only "something new on host X" |
| Moving communities between hosts | | §8.7 |
| SelfRemove-based leaving | | Q9 |
| Recovery code wrapper | wrapper kind `recovery` | Q2 |
| Hybrid signatures in MLS handshake messages (needs an MLS hybrid signature scheme) | | Q10 |
| Encrypted channel names and topics | | Q5 |
| Lazy member lists for large communities | | when communities exceed 1000 members |
| Re-encrypting inner signatures on migration | | not needed for H9 (§8.5 rule 4); later if ever |

### 9.3 Continuity (core §11)

Hosts apply the continuity profiles of core §11.2 to sessions of actors whose home server they
deem unreachable. The operations harmony-chat adds:

- Restricted profile: every `GET` (reading stored data), and the gateway.
- Availability profile (core §11.2.3): the above, and sending a message
  (`POST /channels/{id}/messages` with `kind` `message`). The host stores the message with
  `verification: "degradedContinuity"`, shows it as such to every viewer, and resolves it
  by core §11.4. Edits, reactions, deletes, invites, joins, moderation and everything else are
  refused with `CONTINUITY_RESTRICTED`: they are not non-sensitive writes in this sense.
- Baseline profile: no chat route; baseline sessions do not use chat (core §6.4).

Message objects carry `verification` (`currentVerified` unless degraded or resolved to `revoked`).

The first implementation (tasks X1 and X2) MUST ship everything in this list, and nothing in
it may need manual setup by an admin or a user.
