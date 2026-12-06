<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.10 Failure handling and user-facing states

Clients MUST NOT show "unable to decrypt", key errors, or any wording about keys in normal use.
Each envelope is in one internal state:

| State | Cause | Client behaviour |
|---|---|---|
| `ready` | Decrypted and verified. | Show. |
| `pending_epoch` | Envelope's epoch is newer than the client's group state, or client not yet in the group. | Fetch commits / welcome / join by external commit, then retry. Not shown; the channel shows its normal loading skeleton for at most 10 s. |
| `pending_key` | Older epoch, key missing. | Request (§4.6.4). Not shown individually. If the visible page contains such messages, show one neutral divider "Earlier messages are syncing" at the boundary. Retry on `history.update`, on reconnect, and after 5 s, 30 s, 2 min, 10 min, then hourly. |
| `pending_verify` | Certificate not yet available. | Retry per core §9.6. Not shown. |
| `unavailable` | Request `denied`, or still pending after 30 days. | Not shown; the channel starts after the last shown message, as if history began there (as in Discord without "Read Message History"). |
| `rejected` | Signature invalid, AEAD failure with a confirmed key, inner/outer mismatch. | Not shown; logged locally only. |

A sender never blocks on keys: sending always uses the current epoch, which the sender can
derive. On `STALE_EPOCH` or `GROUP_PENDING` the client catches up and resends with the same
`client_ref`, invisibly.
