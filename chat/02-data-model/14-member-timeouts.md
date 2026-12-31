<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.14 Member timeouts (v0.2)

A timeout stops a member from posting for a while without removing them. While a timeout is
active the host refuses `message`, `edit` and `reaction` envelopes of the member in the
community's channels with `MEMBER_TIMED_OUT` and `details.until` (§5.1). Reading, leaving and
every other action stay possible. A timeout lasts at most 28 days, ends by itself, and can be
cleared early. It needs `KICK_MEMBERS` and the role hierarchy of §2.3 (the owner cannot be timed
out), and is recorded in the audit log. The host sends `member.timeout` to the community's
members when one is set or cleared.

A timeout belongs to the community and the person, not to the membership: leaving (or being
removed) does not end it. The person may join again, but cannot post until it ends; it can be
cleared also while they are away. When the account moves (§8.4), the new account gets a copy and
the old one keeps its own. A timeout does not hold the community's owner: a timed-out member
who becomes the owner can post. While timed out, a member can also neither start nor rename a
thread.
