<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.12 Bots

Bots are automated actors (core §6.9) with `bot: true` in their profile. Each bot session is a
device with its own credential, key packages and vault, exactly like a human's, and uses the
same client library. A bot joins a community through an invite accepted by its operator; it
gets history keys only if granted `READ_MESSAGE_HISTORY`. A community member's client SHOULD
show a "bot" badge. A bot receives slash commands as ordinary encrypted messages (§2.20.4) and registers them with the host (§2.20.3). v0.1 has no unencrypted bot APIs. Webhooks (§2.20, v0.2) are the one plaintext way in, and are labelled as such.
