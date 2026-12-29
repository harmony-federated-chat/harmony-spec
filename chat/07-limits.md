<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## 7. Limits

Servers MAY raise limits; they MUST NOT lower them below these defaults, except for the
configurable ones marked (c).

| Item | Default |
|---|---|
| Message `text` | 4000 characters |
| Encrypted plaintext of an envelope | 64 KiB before padding |
| Envelope request body | 128 KiB |
| Attachments per message | 10 |
| Attachment size (ciphertext) | 25 MiB (c); a server names its own in `ready` (§6.3.1) |
| Attachment storage per actor per host (v0.2) | 1 GiB (c), and per actor by the host's administrators; 0 = no limit (§5.11.1) |
| Attachment storage of all actors of one other server together, per host (v0.2) | 10 GiB (c); an attachment counts at least 4 KiB (§5.11.1) |
| Embeds per message | 5 |
| Edits kept per message | 100: the first and the latest ones |
| Member changes (`PATCH` of a member) | 60 per minute per actor; 600 where the actor has `MANAGE_ROLES` |
| Overwrites per channel or category | 100 (§2.5.3) |
| Gateway events kept for a resume, per session | 8 MiB (c) |
| Reactions per message | 20 distinct tags |
| Community name, channel name, role name | 100 characters |
| Channels and categories per community | 500 |
| Roles per community | 250 |
| Members per community | 10 000 in v0.1 (c); see Q11 |
| Communities per actor per host | 200 |
| Group DM participants | 10 (including the creator) |
| Invites per community | 1000 active |
| Unused key packages per device | 100 (provider keeps), refill below 20 |
| Key package claims | 60 per minute per claiming session, 20 per minute per target actor and claimer |
| Adds / removes per commit | 50 / 100 |
| Commit body (commit + GroupInfo + Welcome) | 32 MiB |
| History request entries | 1000 per request, 10 requests per minute per device |
| Keys per `history_share` / `device_sync` message | 1000 |
| Targeted application messages per sender per epoch | 500 |
| Device statements evaluated per actor (§4.2.7) | 700 approvals (c); 500 revocations checked (c); kept per root, not counting superfluous ones: 25 revocations per signer and 50 besides the first of each signer (c), and 50 per signer that wait for the date of the one in their place (c); each of at most 32 keys and 500 kept statements |
| Size of the approvals a provider keeps per actor since the newest root (§4.2.7) | 6 MiB; revocations not counted |
| Statements dated ahead of the clock (§4.2.7) | 24 hours (c) |
| `revocation` message (§4.6.5) | 32 approvals, 512 KiB; 16 waiting per actor, 4 per signer (c) |
| Vault records | 50 per request, 100 000 total per actor |
| Message sends | 5 per 5 seconds per actor per channel; 50 per 10 seconds per actor per host |
| Typing | 1 per 5 seconds per actor per channel |
| Read receipts (v0.2) | `read.update` 1 per 2 seconds per actor per community channel; `read-positions` pages of 100 |
| Reactions | 10 per 5 seconds per actor |
| Inbox items | 20 per hour per sender per recipient |
| DM requests (v0.2) | 30 per hour per sender actor (c), 300 per hour per sending server other than the provider (c), 500 pending items of each kind per recipient (c), of the requests among them at most 50 from one other server (c), neither applied to a sender the recipient has accepted; requests are deleted after 30 days (c); 30 pending `dm` items per sender actor and recipient (c); what is beyond is dropped, and the sender is answered as always; one message into a channel whose participants are all pending; first message 2000 characters, sealed request 16 KiB |
| Upload slot validity | 1 hour, then a slot without content is deleted and counts no longer; unattached uploads deleted after 24 hours |
| Public images | 2 MiB; 2000 stored per other server (c); 200 per owner in use, or not yet used for less than a day, emoji and stickers apart; 20 uploads per minute per actor; those no longer used deleted after 30 days, those never used a day after the upload (§5.12) |
| Upload slots | 60 per minute per actor |
| Slow mode | 0–21600 seconds |
| Member timeout | at most 28 days |
| Audit log retention | 90 days (c), at least 7 |
| Content rules per channel | 50 rules, 100 patterns each, 200 characters per pattern |
| Profile `bio` (v0.2) | 256 characters |
| Signed profile (v0.2) | 16 KiB; `issued_at` at most 5 minutes in the future (§2.11.7) |
| Custom emoji (v0.2) | 50 static and 50 animated per community; 512 KiB and 256 px per file |
| Pictures of emoji from outside the community (v0.2, §2.16.6) | 10 per message or edit, 1 per reaction; 512 KiB, 256 px and 512 frames each |
| Stickers (v0.2) | 30 per community; 1 MiB and 512 px per file |
| Pins (v0.2) | 50 per channel |
| Threads (v0.2) | 1000 unarchived per channel; name 1–100 characters; 5 new threads per minute per actor per channel |
| Persona certificate lifetime (v0.2) | 30 days at most (clients use 14) |
| Webhooks (v0.2) | 15 per channel, 100 per community; name and `username` 1–80 characters; `content` 1–4000 characters; request body 16 KiB; 30 posts per minute per webhook, 5 per 5 seconds per channel |
| Bot commands (v0.2) | 100 per bot and community; 10 options per command; name 1–32 characters, description 1–100 |
| Custom status and activity (v0.2) | text 128 characters; unicode emoji 32 bytes; expiry at most 7 days ahead |
| History moves (§8.6–§8.10) | archive upload parts 64 MiB; community reservation 7 days; personal archive storage 10 GiB per actor (c) |
| Push (v0.2) | one subscription per device; endpoint 2048 bytes; one push per device and channel per 30 seconds, and one at the end of them for what was held back (c); 5 delivery attempts; TTL 1 hour |
