<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.14 Vault (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /vault` | Own | → `{ "vault_id": ULID, "wrappers": [Wrapper], "record_count": number, "frozen"?: true, "frozen_vaults"?: [FrozenVault] }` or 404 |
| `POST /vault` | Own | `{ "vault_id": ULID, "wrappers": [Wrapper], "approver"?: b64u }` → 201; 409 `ALREADY_EXISTS` if one is in use; 409 `VAULT_REPLACED` if `approver` was ever revoked, or is not the one that counts while the others are frozen (below). `approver` is the fingerprint of the vault approver key (§4.2.7); clients MUST send it |
| `PUT /vault/wrappers/{id}` | Own | Wrapper with `"vault_id"?`, the vault whose key it wraps → Wrapper. `VAULT_REPLACED` as for records. Clients MUST send `vault_id`; it is not stored |
| `DELETE /vault/wrappers/{id}` | Own | → 204 (the last wrapper cannot be deleted while records exist; those of a frozen vault cannot be deleted: `VAULT_REPLACED`) |
| `POST /vault/records` | Own | `{ "vault_id"?, "records": [Record] }` (≤ 50) → 204. `vault_id` names the vault the records are sealed for; if that is not the one in use, `VAULT_REPLACED` and nothing is stored. Clients MUST send it, and seal nothing more for that vault on `VAULT_REPLACED` or `NOT_FOUND` |
| `GET /vault/records` | Own | `?vault_id=<id>&after=<id>&limit` (≤ 500) → `{ "items": [Record], "next" }`. Without `vault_id`: the vault at the top of `GET /vault` |
| `POST /vault/finished` | Own | `{ "vault_id": ULID }` → 204: everything in this frozen vault is in the one in use too (§4.9.4). 404 if it is not a frozen vault of the actor |
| `DELETE /vault` | Own, core sensitive action (core §6.6) | → 204. Deletes the frozen vaults as well |

An actor has at most one vault **in use**, and any number of **frozen** ones. A vault is frozen in the
transaction that stores a revocation (§4.2.7) of its approver key. If `POST /vault` did not name that key,
the vault is frozen if the request says `freeze` with its ID, or if it revokes every vault approver key
that counted.

- A frozen vault is read as before. Records and wrappers for it answer `VAULT_REPLACED`, and so do those
  that name no vault while the actor has a frozen one, since they may be sealed with the old key.
- `frozen_vaults` lists them, the newest first, only if there are any: `{ "vault_id", "wrappers",
  "record_count", "frozen_at", "finished_at", "goes_at" }` (ms). `goes_at` is when the provider deletes it
  at the earliest; both are null until it is finished. If none
  is in use, the newest frozen one is at the top, with `"frozen": true`.
- While an actor has a frozen vault and none in use, `POST /vault` is refused with `VAULT_REPLACED` without
  `approver`, and also if a vault approver key is approved and `approver` is not one of those. Otherwise
  any session could put its own key in the place of the one that the actor's devices agreed on.
- `POST /vault/finished` is refused with `VALIDATION_FAILED` if no vault is in use, if that one is empty,
  or if it has no wrapper though the frozen one has. The first call counts; there is no way back. It needs
  no step-up: the old backup can be read for another 30 days, and clients show until when.
- The provider deletes a frozen vault 30 days after it was finished, and only while the actor has another
  vault with records. It never deletes one that was not finished.

Clients MUST tell the user before `DELETE /vault` that the old backups go with it, and that history that
is only in them is lost.

Creating and replacing wrappers is not a sensitive action (wrappers only add ways to unlock a
key the caller already holds). Deleting the vault is.
