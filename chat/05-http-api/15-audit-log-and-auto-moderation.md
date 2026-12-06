<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.15 Audit log and auto-moderation (host, v0.2)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /communities/{id}/audit-log` | S, `VIEW_AUDIT_LOG` | `?before=<id>&limit&actor=<FID>&action=<name>&target_id=<id>` → `{ "items": [AuditEntry], "next": string? }` newest first; `before` is the cursor (the `next` of the previous page), `limit` 1–100 (default 50). `action` is an exact name, or a prefix ending in `.` such as `member.`. |
| `GET /communities/{id}/automod` | S, `MANAGE_COMMUNITY` or `MODERATE_REPORTS` | → `{ "host_rules": HostRules }` (§2.15a); the default is `{ "enabled": false }` |
| `PUT /communities/{id}/automod` | S, `MANAGE_COMMUNITY` | `{ "host_rules": HostRules, "reason"?: string }` → same. Validation: `mention_limit.max` 1–1000; `rate.messages` 1–100 and `rate.seconds` 1–3600; `attachments.max_count` 0–10; `new_member.seconds` 1–2592000; `timeout_seconds` 60–2419200; `actions` from `block`, `alert`, `timeout`. The change is recorded as `automod.update`. |
| `GET /channels/{cid}/automod-rules` | S, `VIEW_CHANNEL` | → `{ "envelope": Envelope? , "updated_at": ts? }` the stored encrypted content rules (§2.15b) of the channel, or `{ "envelope": null }` |
| `PUT /channels/{cid}/automod-rules` | S, `MANAGE_COMMUNITY` | an envelope (§2.9.1, `kind: "message"`, no `id` or `created_at`) whose encrypted body is `{ "automod_rules": <document> }` → `{ "envelope", "updated_at" }`. The host checks it like a message (§5.9.2 steps 1–3) but stores it in place of the previous one and keeps it out of the message list. Emits `automod.rules_update`. Counts as `automod.update` (`client_rules`) in the audit log. `DELETE /channels/{cid}/automod-rules` (same permission) removes it. |

An entry of the log is the object of §2.12. The log endpoint never returns more than the
retention limit (§2.12).
