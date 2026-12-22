<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.4 Delivery service and membership changes

#### 4.4.1 Ordering

For each group the host keeps the current epoch and accepts exactly one commit per epoch
(first valid commit wins). Accepted commits are numbered by the epoch they create and are
delivered to every device of `R(g)` after the commit, in epoch order (§6.4). A device that
missed commits fetches them with `GET /mls/groups/{gid}/commits` before doing anything else in
that group.

A content envelope for group `g` is accepted only if its `epoch` equals the current epoch of
`g` (else `STALE_EPOCH`). Because a removal always creates a new epoch, removed devices cannot
derive the key of any content accepted after their removal.

#### 4.4.2 Commit leases

To avoid commit storms, the host decides which device commits pending membership changes. It
sends `mls.reconcile` to one online device that is in `R(g)` (preference: keeper devices, then
the device that caused the change, then the device with the most recent activity), with a lease
id valid for 30 seconds. Commits that carry a `lease_id` are expected; commits without a lease
(external joins, self updates) are allowed but may conflict and are retried by their sender.

If the lease expires without a commit, the host leases another device: a device that let a lease
of the group expire is asked after all others, until it commits to the group. If no device of `R(g)`
is online, changes wait; pending adds of devices that come online are handled by their own
external join (§4.4.5), and pending removes wait (removed devices are already cut off from
content by the host, §3.4).

When a device connects (after `ready`), the host sends it again the `mls.reconcile` and
`mls.group_needed` of the leases it still holds, those neither used nor expired whose group is
still at the lease's epoch, with the same `lease_id` and `expires_at`: a page that was reloaded or
an app that was restarted lost them. A device may therefore get a lease twice. This gives it
nothing more: a lease can be used once, for one epoch, and the host checks the commit against
`D(g)` when it arrives (§4.4.4). Holders that are not served any more (below) are sent none.

The host batches: it sends a new `mls.reconcile` at most once per 2 seconds per group, and each
lease lists at most 50 adds and 100 removes.

A device that is still in `R(g)` while its actor is no longer entitled to the group (kicked,
banned, left, blocked, or no longer able to view the channel) is served nothing of the group until
the commit that removes it: the host answers `NOT_FOUND` to its reads, refuses its commits of every
kind and its application messages with `NOT_ENTITLED`, sends it no application messages or history
requests, and of the `mls.commit` events only the one that removes it (to a blocked member not even
that one, §3.2.1). This does not cover a device of an entitled actor, such as an unapproved device
from before device approval (§4.2.7).

#### 4.4.3 Reconciliation commit

On `mls.reconcile { add, remove, rotate }` the leased device:

1. Processes all pending commits so it is at the lease's epoch.
2. For `add` entries, claims one key package per device from the device's provider (§5.10.1).
   It validates each key package's credential (§4.2.4) and checks that the credential's FID and
   session ID match the entry. Devices without a key package are skipped (they join by external
   commit later).
3. Creates one commit with `Add` proposals for the valid key packages and `Remove` proposals for
   the listed leaves, with an update path. If `rotate` is `true` and there is nothing to add or
   remove, it creates an empty commit with an update path.
4. Stores its state with the pending commit durably, then uploads the commit with the new
   GroupInfo and the Welcome (if any) via `POST /mls/groups/{gid}/commits` with the `lease_id`.
5. On `COMMIT_CONFLICT`, processes the commit the host has for that epoch and does nothing else
   (the host will lease again if work remains): it merges its pending commit if that is the one,
   and discards it otherwise. It does the same when the answer is lost (also an answer of 408:
   the host's time limit ran out, and it may still store the commit), and after a restart
   before it uses another lease of the group. If the host does not have a commit whose answer
   was lost, the device MAY post the same commit again while the lease is live.

The state MUST be stored before a commit of any kind, a new group or an application message is
sent, and before a Welcome or a received application message is deleted at the host. A device that restarts with older state would
otherwise lack the group, or use a key and nonce again. A client with a message to send whose
state turns out to be lost resyncs (§4.4.7) and then sends it.

The committing client MUST check that every leaf it removes is listed in the lease, and that
every device it adds is listed in the lease and has a valid credential. It cannot verify the
host's claim that a device is entitled; see the threat model (§4.13).

#### 4.4.4 Host validation of commits

On `POST /mls/groups/{gid}/commits` the host MUST:

1. Check `epoch` equals the group's current epoch, else `COMMIT_CONFLICT` with the current epoch.
2. Process the commit with its public view of the group; reject invalid commits
   (`INVALID_COMMIT`).
3. Validate every added or updated leaf's credential (§4.2.4).
4. Check proposals:
   - `Add`: the key package's credential names a device in `D(g)` that is not already in
     `R(g)` (except §4.4.7).
   - `Remove`: the leaf's device is not in `D(g)`, or is a stale leaf (§4.4.7), or the committer
     holds a lease listing it.
   - Committer: a member of `R(g)`, or for external commits a device in `D(g)` authenticated as
     the request's session.
   - No disallowed proposal types (§4.2.2).
5. Check the uploaded GroupInfo is for the new epoch and contains the ratchet tree.
6. Atomically store the commit, GroupInfo and Welcome, advance the epoch, and emit `mls.commit`
   to all devices of the old and new roster and `mls.welcome` to each added device. The host does
   this also when the committer's connection is gone by then.

#### 4.4.5 External joins

A device in `D(g)` but not in `R(g)` joins by external commit:

1. `GET /mls/groups/{gid}/group-info` (only devices in `D(g)` may fetch it).
2. Verify the GroupInfo signature, the `harmony_group` extension, and all leaf credentials.
3. Build an external commit (openmls `MlsGroup::external_commit_builder`), upload it with
   `kind: "external_join"` and the new GroupInfo.
4. On `COMMIT_CONFLICT`, fetch the new GroupInfo and retry (up to 5 times, with 0–2 s random
   backoff).

Clients perform external joins on every connect for each group in `GET /mls/groups` with
`member: false`, and on `mls.join_needed`.

#### 4.4.6 Removals

Devices are removed by reconciliation when they leave `D(g)`: kick, ban, leave, lost
`VIEW_CHANNEL`, DM participant removed, session revoked or retired, or credential invalid. The
host stops serving content and gateway events of the group to a device as soon as it leaves
`D(g)`, before the commit exists.

A client that sees a leaf with an invalid credential (e.g. revoked session) in a group SHOULD
report it with `POST /mls/groups/{gid}/stale-leaves` (§5.10.3); the host verifies and adds it to
the next lease's removes.

Leaving: the leaving client calls the leave route (§5.4, §5.6); the host removes the actor's
devices from `D(g)` and reconciles. MLS SelfRemove is not used in v0.1 (Q9).

A device that was removed and is added again still has the old group. It takes the Welcome when it
is for a later epoch than that group, and drops the old group only after the Welcome passed every
check: it opens with a key package of the device, its group, epoch and `harmony_group` extension
are those the host names, and all leaves are valid (§4.2.4). A Welcome that fails changes nothing;
the device then joins by external commit if it is not at the Welcome's epoch otherwise. History
keys are kept in any case.

#### 4.4.7 Lost state and resync

A device that lost or corrupted its state for a group (storage cleared, fork detected) generates
a new MLS signature key and credential and joins by external commit with `kind: "resync"`. The
host accepts it although the session already has a leaf, and puts the old leaf in the next
lease's removes. History keys the device had are recovered from the vault or its other devices.
The leaves of the GroupInfo are checked before the old state is dropped. A commit refused for a
device without approval is no lost state: see §4.2.7.

#### 4.4.8 Periodic update

For post-compromise security, the host sets `rotate: true` in a lease when a group's epoch is
older than 7 days and the group had content in that time. Clients do not schedule updates
themselves.
