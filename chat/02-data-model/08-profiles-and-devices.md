<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.8 Profiles and devices (provider-side)

Profile (public, plaintext, stored by the provider):

```json
{ "fid": "alice@example.org", "display_name": "Alice", "avatar": "01JE...", "bot": false,
  "bio": null, "banner": null }
```

`display_name` is 1–32 characters or `null` (clients then show the FID localpart). `avatar` is a
public image id on the provider (§5.12). `bot` is `true` for automated actors (core §6.9).
(v0.2) `bio` is plain text of 1–256 characters or `null`, and `banner` a public image id like
`avatar`; §2.11.1 has the rules. (v0.2) `created_at` (milliseconds, read-only, may be absent) is
when the provider made the account; it belongs to the root profile only and a client does not show
it where a persona is presented (it would date the account behind the persona).

Device (provider-side, one per active session that has published key packages):

```json
{ "fid": "alice@example.org", "session_id": "a1b2c3", "client_hint": "Firefox on Linux",
  "key_packages": 17, "keeper": false }
```
