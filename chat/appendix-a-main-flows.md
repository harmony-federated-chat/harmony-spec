<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../harmony-chat.md).

## Appendix A. Main flows (informative)

**Send a message.** Client ensures it is at the group's current epoch → builds payload P, signs
it → pads and encrypts with `CK(c, g, e)` → builds and signs the outer TBS → `POST` the envelope →
on `STALE_EPOCH` processes commits and retries with the same `client_ref`.

**Join a community by invite.** `GET /invites/{code}` (preview) → FSAT on the host if foreign →
`POST /invites/{code}/accept` → `PUT /me/spaces/...` on the provider → subscribe to the host's
gateway → `ready` → external join of each entitled group (or Welcome from a reconciling device)
→ `GET /channels/{cid}/key-epochs` → `POST /history/requests` → shares arrive as
`mls.app_message`.

**New device.** Login → ID-Cert → MLS key and credential → key packages to provider → personal
group (external join) → `device_sync` from another device, or vault unlock with passkey PRF →
space list → connect to hosts → external joins → done; history is already local from the vault
or device sync.

**Kick.** Moderator `DELETE /communities/{id}/members/{fid}` → host removes the actor's devices
from `D(g)` and stops serving them → `mls.reconcile` to a member device → commit with Removes →
new epoch keys the kicked devices cannot derive.

**Channel made private.** Admin adds a `VIEW_CHANNEL` deny overwrite for `@everyone` and an allow
for a role → new scope id → `mls.group_needed` to the admin's device → group created → channel's
`group_id` updated → reconciliation adds role members' devices → new messages use the new group.
Earlier messages remain encrypted under the old group's keys, which the new members already
have (they were in the old group) or request.
