<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.11 Moderation reports

A report carries the reporter's decrypted copy of the message and the author's signature, so
anyone receiving it can verify the author wrote it, and no one can forge it:

1. The reporter sends `POST /reports` (§5.9.7) with the envelope, the exact decrypted plaintext
   bytes (without padding) and the author's ID-Cert.
2. The host checks that the envelope equals the stored one (same `signature`), that the
   plaintext's payload fields match the envelope (§4.8.2) and that the inner signature
   verifies. It rejects the report otherwise.
3. The host stores the report and emits `report.create` to members with `MODERATE_REPORTS`
   (community channels) and makes it available to the host operator (all reports, including
   DMs).

Reporting reveals that message's plaintext to the host and moderators, and only that message.
Clients MUST tell the reporter this before sending. Clients include at most 5 previous messages
of the channel as context, each with its own evidence, only if the reporter opts in.
