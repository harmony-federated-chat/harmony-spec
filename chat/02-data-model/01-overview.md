<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

## 2. Data model

### 2.1 Overview

```
Host server
 ├─ Community ─┬─ Roles (incl. @everyone)
 │             ├─ Members ── role ids, nickname
 │             ├─ Channels: category | text | announcement | voice
 │             │     └─ Messages (encrypted envelopes) ── edits, reactions, attachments
 │             ├─ Invites, Bans, Reports
 │             └─ MLS groups, one per scope
 └─ DM channels (dm | group_dm) ── one MLS group each

Provider (per actor)
 ├─ Profile, device list, key packages
 ├─ Inbox (DM notifications), space list
 └─ Vault (encrypted key backup), personal MLS group
```
