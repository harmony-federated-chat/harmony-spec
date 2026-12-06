<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.15 Auto-moderation (v0.2)

Message content is end-to-end encrypted, so the host cannot read text and cannot filter it.
Auto-moderation therefore has two parts with different guarantees.

**(a) Host rules on metadata.** The host enforces them, so they bind every client. They use
only what the host already sees (§3.4). A community has at most one rule set:

```json
{
  "enabled": true,
  "mention_limit": { "max": 10 },
  "rate": { "messages": 5, "seconds": 10 },
  "attachments": { "max_count": 3, "max_bytes": 5242880 },
  "new_member": { "seconds": 600, "block_attachments": true, "block_mention_everyone": true },
  "actions": ["block", "alert", "timeout"],
  "timeout_seconds": 600,
  "exempt_roles": [ "01JE7R4B..." ],
  "exempt_channels": []
}
```

| Rule | Meaning |
|---|---|
| `mention_limit.max` | Most distinct mentions in one message, counted in `mention_hints`: users, roles, and 1 for `everyone` (§2.9.1). |
| `rate` | Most `messages` one member may send in the community per `seconds`, across channels. Counted on accepted `message` envelopes. |
| `attachments` | Most files per message (`attachment_ids`), and the most ciphertext bytes in total (the host sees blob sizes). |
| `new_member` | For `seconds` after `joined_at` the member may not attach files and/or mention `everyone` (from the hints). The host knows no account age for members of other servers, so only time in this community counts. |

`actions`: `block` refuses the envelope with `AUTOMOD_BLOCKED` (`details.rule` names the rule);
`alert` records an `automod.trigger` entry (actor `system`) and
sends `audit.create` to members with `VIEW_AUDIT_LOG` and `automod.alert` to those with
`MODERATE_REPORTS`; `timeout` times the sender out for `timeout_seconds` (§2.14; recorded as
`member.timeout` by `system`). If `block` is absent the message is still accepted, so a rule can
be "alert only". Members with `MANAGE_MESSAGES`, `MANAGE_COMMUNITY`, `ADMINISTRATOR`, the
owner, and holders of an `exempt_roles` role are not subject to the rules; `exempt_channels`
exempts those channels. Only `MANAGE_COMMUNITY` can change the rule set (`automod.update` in
the log). Rules can only act on what is visible: nothing here can look at message text.

**(b) Content rules (keywords and regular expressions).** They are stored in the community
**encrypted**, so the host cannot read them and learns nothing about the filtered words. They
are enforced by **clients**:

- The rule set is a JSON document, signed and encrypted like a message body of the channel it
  applies to (§4.7, §4.8). It is stored once per channel (`PUT /channels/{cid}/automod-rules`),
  sealed with that channel's current history key, so everyone who can read the channel can read
  its rules and nobody else can. An editor applying a rule to several channels stores one copy in
  each. A client that cannot decrypt a copy (a member joined later without
  `READ_MESSAGE_HISTORY` and has no key for that epoch) does not enforce it: enforcement is a
  courtesy. Clients with `MANAGE_COMMUNITY` SHOULD store the rules again when the epoch of the
  channel changes.
- Document: `{ "version": 1, "rules": [ { "id": ULID, "name": string, "kind": "keyword" | "regex", "patterns": string[], "case_sensitive": bool, "actions": ("block" | "flag" | "timeout")[], "timeout_seconds"?: number, "exempt_roles"?: ULID[] } ] }`. At most 50 rules and 100 patterns per rule, each pattern ≤ 200 characters. `keyword` patterns match whole words, case-insensitively unless `case_sensitive`; a trailing `*` matches a word prefix.
- Regular expressions use a linear-time engine (no backreferences or look-around, e.g. RE2 syntax or Rust's `regex` crate), and clients MUST bound the compiled size and MUST NOT run an engine that can backtrack exponentially. A pattern that does not compile is reported to the editor and ignored by everyone else.
- **Senders' clients** check the text before sending. On a match with `block` they refuse to send and show which rule matched. This is a courtesy: a modified client can skip it, and the host cannot tell.
- **Moderators' clients** (members with `MODERATE_REPORTS`) check each message they receive and decrypt, and each message of a channel they open. On a match: `flag` marks the message for moderators (and hides its content behind a warning) and files a report with the message as evidence (§4.11, `automod_rule` set in the request, §5.9.7); `timeout` additionally times the author out (needs `KICK_MEMBERS`; best effort); `block` hides the message for that moderator and flags it. Several moderators' clients may file the same report: the host keeps one open automod report per message.
- What clients cannot do: stop a client that does not run the check, and filter attachments' contents or names (the host and other clients cannot see them either).
