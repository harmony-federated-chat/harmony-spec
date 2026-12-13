<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# harmony-chat Extension Specification

| Detail | Value |
|---|---|
| Name | harmony-chat |
| Kind | p2 app extension (polyproto-core §13.1) |
| Namespace | `harmony-chat` (see §1.2) |
| Version | `v0.1.0` (draft; §3.3 DM tie-break and §5.2 space folders added 2026-12-04) |
| Base path | `/.p2/harmony-chat/v0/` |
| Gateway service channel | `harmony-chat` |
| Depends on | polyproto-core `1.0.0-beta.16` ([core.md](https://polyproto.org/docs/protocols/core)) |
| Uses | MLS, [RFC 9420](https://www.rfc-editor.org/rfc/rfc9420) |

Semantic Versioning 2.0.0 is used to version this document (core §13.3).

The specification is split into one file per part in [`chat/`](chat/). Section numbers
are stable: "§4.3" means the same section wherever it is cited. New sections go in
the file of their part (or a new file in the part's folder) and get a line here.

## Contents

- [1. Scope and conventions](chat/01-scope-and-conventions.md)
  - [1.1 Scope](chat/01-scope-and-conventions.md#11-scope)
  - [1.2 Namespace](chat/01-scope-and-conventions.md#12-namespace)
  - [1.3 Conventions](chat/01-scope-and-conventions.md#13-conventions)
  - [1.4 Data types and encodings](chat/01-scope-and-conventions.md#14-data-types-and-encodings)
- [2. Data model](chat/02-data-model/01-overview.md) (folder [`02-data-model/`](chat/02-data-model/))
  - [2.1 Overview](chat/02-data-model/01-overview.md#21-overview)
  - [2.2 Community](chat/02-data-model/02-community.md#22-community)
  - [2.3 Roles](chat/02-data-model/03-roles.md#23-roles)
  - [2.4 Channels](chat/02-data-model/04-channels.md#24-channels)
  - [2.5 Permissions](chat/02-data-model/05-permissions.md#25-permissions)
  - [2.6 Members](chat/02-data-model/06-members.md#26-members)
  - [2.7 Invites](chat/02-data-model/07-invites.md#27-invites)
  - [2.8 Profiles and devices (provider-side)](chat/02-data-model/08-profiles-and-devices.md#28-profiles-and-devices-provider-side)
  - [2.9 Messages](chat/02-data-model/09-messages.md#29-messages)
  - [2.10 Read state, typing, presence](chat/02-data-model/10-read-state-typing-presence.md#210-read-state-typing-presence)
  - [2.11 Profile pages and personas (v0.2)](chat/02-data-model/11-profile-pages-and-personas.md#211-profile-pages-and-personas-v02)
  - [2.12 Audit log (v0.2)](chat/02-data-model/12-audit-log.md#212-audit-log-v02)
  - [2.13 Slow mode (v0.2)](chat/02-data-model/13-slow-mode.md#213-slow-mode-v02)
  - [2.14 Member timeouts (v0.2)](chat/02-data-model/14-member-timeouts.md#214-member-timeouts-v02)
  - [2.15 Auto-moderation (v0.2)](chat/02-data-model/15-auto-moderation.md#215-auto-moderation-v02)
  - [2.16 Custom emoji and stickers (v0.2)](chat/02-data-model/16-custom-emoji-and-stickers.md#216-custom-emoji-and-stickers-v02)
  - [2.17 Pins (v0.2)](chat/02-data-model/17-pins.md#217-pins-v02)
  - [2.18 Threads, forums and announcements (v0.2)](chat/02-data-model/18-threads-forums-announcements.md#218-threads-forums-and-announcements-v02)
  - [2.19 Custom status and activities (v0.2)](chat/02-data-model/19-status-and-activities.md#219-custom-status-and-activities-v02)
  - [2.20 Integrations: webhooks and bot commands (v0.2)](chat/02-data-model/20-integrations.md#220-integrations-webhooks-and-bot-commands-v02)
  - [2.21 Push notifications and notification settings (v0.2)](chat/02-data-model/21-push-notifications.md#221-push-notifications-and-notification-settings-v02)
- [3. Hosting and federation](chat/03-hosting-and-federation.md)
  - [3.1 Hosts](chat/03-hosting-and-federation.md#31-hosts)
  - [3.2 Members from other servers](chat/03-hosting-and-federation.md#32-members-from-other-servers)
  - [3.3 Finding people and DMs](chat/03-hosting-and-federation.md#33-finding-people-and-dms)
  - [3.4 What the host stores and sees](chat/03-hosting-and-federation.md#34-what-the-host-stores-and-sees)
  - [3.5 Ownership transfer](chat/03-hosting-and-federation.md#35-ownership-transfer)
- [4. Encryption](chat/04-encryption/01-principles.md) (folder [`04-encryption/`](chat/04-encryption/))
  - [4.1 Principles](chat/04-encryption/01-principles.md#41-principles)
  - [4.2 MLS profile](chat/04-encryption/02-mls-profile.md#42-mls-profile)
  - [4.3 Groups and scopes](chat/04-encryption/03-groups-and-scopes.md#43-groups-and-scopes)
  - [4.4 Delivery service and membership changes](chat/04-encryption/04-delivery-service-and-membership-changes.md#44-delivery-service-and-membership-changes)
  - [4.5 Multi-device](chat/04-encryption/05-multi-device.md#45-multi-device)
  - [4.6 History keys](chat/04-encryption/06-history-keys.md#46-history-keys)
  - [4.7 Content encryption](chat/04-encryption/07-content-encryption.md#47-content-encryption)
  - [4.8 Signing and verification](chat/04-encryption/08-signing-and-verification.md#48-signing-and-verification)
  - [4.9 Vault (key backup)](chat/04-encryption/09-vault.md#49-vault-key-backup)
  - [4.10 Failure handling and user-facing states](chat/04-encryption/10-failure-handling-and-user-facing-states.md#410-failure-handling-and-user-facing-states)
  - [4.11 Moderation reports](chat/04-encryption/11-moderation-reports.md#411-moderation-reports)
  - [4.12 Bots](chat/04-encryption/12-bots.md#412-bots)
  - [4.13 Threat model](chat/04-encryption/13-threat-model.md#413-threat-model)
  - [4.14 Labels and identifiers](chat/04-encryption/14-labels-and-identifiers.md#414-labels-and-identifiers)
- [5. HTTP API](chat/05-http-api/01-conventions.md) (folder [`05-http-api/`](chat/05-http-api/))
  - [5.1 Conventions](chat/05-http-api/01-conventions.md#51-conventions)
  - [5.2 Space list and profile (provider)](chat/05-http-api/02-space-list-and-profile.md#52-space-list-and-profile-provider)
  - [5.3 Communities (host)](chat/05-http-api/03-communities.md#53-communities-host)
  - [5.4 Members and bans (host)](chat/05-http-api/04-members-and-bans.md#54-members-and-bans-host)
  - [5.5 Channels and roles (host)](chat/05-http-api/05-channels-and-roles.md#55-channels-and-roles-host)
  - [5.6 DMs (host)](chat/05-http-api/06-dms.md#56-dms-host)
  - [5.7 Invites (host)](chat/05-http-api/07-invites.md#57-invites-host)
  - [5.8 Read state and typing (host)](chat/05-http-api/08-read-state-and-typing.md#58-read-state-and-typing-host)
  - [5.9 Messages (host)](chat/05-http-api/09-messages.md#59-messages-host)
  - [5.10 MLS delivery service](chat/05-http-api/10-mls-delivery-service.md#510-mls-delivery-service)
  - [5.11 Attachments (host)](chat/05-http-api/11-attachments.md#511-attachments-host)
  - [5.12 Public images (host and provider)](chat/05-http-api/12-public-images.md#512-public-images-host-and-provider)
  - [5.13 Inbox (provider)](chat/05-http-api/13-inbox.md#513-inbox-provider)
  - [5.14 Vault (provider)](chat/05-http-api/14-vault.md#514-vault-provider)
  - [5.15 Audit log and auto-moderation (host, v0.2)](chat/05-http-api/15-audit-log-and-auto-moderation.md#515-audit-log-and-auto-moderation-host-v02)
  - [5.16 Emoji, stickers and pins (host, v0.2)](chat/05-http-api/16-emoji-stickers-and-pins.md#516-emoji-stickers-and-pins-host-v02)
  - [5.17 Threads and forums (host, v0.2)](chat/05-http-api/17-threads.md#517-threads-and-forums-host-v02)
  - [5.18 Custom status and activity (host, v0.2)](chat/05-http-api/18-status.md#518-custom-status-and-activity-host-v02)
  - [5.19 Integrations (host, v0.2)](chat/05-http-api/19-integrations.md#519-integrations-host-v02)
  - [5.20 Push notifications (host, v0.2)](chat/05-http-api/20-push.md#520-push-notifications-host-v02)
- [6. Gateway](chat/06-gateway.md)
  - [6.1 Service channel](chat/06-gateway.md#61-service-channel)
  - [6.2 Opcodes](chat/06-gateway.md#62-opcodes)
  - [6.3 Dispatch events](chat/06-gateway.md#63-dispatch-events)
  - [6.4 Ordering and delivery](chat/06-gateway.md#64-ordering-and-delivery)
  - [6.5 Commands](chat/06-gateway.md#65-commands)
- [7. Limits](chat/07-limits.md)
- [8. Migration (core §12)](chat/08-migration.md)
  - [8.1 What a migration moves](chat/08-migration.md#81-what-a-migration-moves)
  - [8.2 Re-signing](chat/08-migration.md#82-re-signing)
  - [8.3 Message batch format](chat/08-migration.md#83-message-batch-format)
  - [8.4 Routes](chat/08-migration.md#84-routes)
  - [8.5 Portable history: principles](chat/08b-portable-history.md#85-portable-history-principles)
  - [8.6 History archive format](chat/08b-portable-history.md#86-history-archive-format)
  - [8.7 Moving a community](chat/08b-portable-history.md#87-moving-a-community)
  - [8.8 When a host disappears or blocks access](chat/08b-portable-history.md#88-when-a-host-disappears-or-blocks-access)
  - [8.9 Personal archive](chat/08b-portable-history.md#89-personal-archive)
  - [8.10 Events and errors](chat/08b-portable-history.md#810-events-and-errors)
  - [8.11 Importing history from other apps](chat/08b-portable-history.md#811-importing-history-from-other-apps)
  - [8.12 Conformance](chat/08b-portable-history.md#812-conformance)
  - [8.13 Open questions (H9)](chat/08b-portable-history.md#813-open-questions-h9)
- [9. Implementation profile v0.1](chat/09-implementation-profile-v0-1.md)
  - [9.1 Required](chat/09-implementation-profile-v0-1.md#91-required)
  - [9.2 Deferred](chat/09-implementation-profile-v0-1.md#92-deferred)
  - [9.3 Continuity (core §11)](chat/09-implementation-profile-v0-1.md#93-continuity-core-11)
- [10. Open questions](chat/10-open-questions.md)
  - [10.1 Decisions (2026-12-03)](chat/10-open-questions.md#101-decisions-2026-12-03)
- [Appendix A. Main flows (informative)](chat/appendix-a-main-flows.md)
