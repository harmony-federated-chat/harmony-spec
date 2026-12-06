<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.12 Bots

Bots are automated actors (core §6.9) with `bot: true` in their profile. Each bot session is a
device with its own credential, key packages and vault, exactly like a human's, and uses the
same client library. A bot joins a community through an invite accepted by its operator; it
gets history keys only if granted `READ_MESSAGE_HISTORY`. A community member's client SHOULD
show a "bot" badge. There are no unencrypted bot APIs or webhooks in v0.1.
