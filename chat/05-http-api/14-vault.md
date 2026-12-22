<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 5.14 Vault (provider)

| Method, path | Auth | Request → Response |
|---|---|---|
| `GET /vault` | Own | → `{ "vault_id": ULID, "wrappers": [Wrapper], "record_count": number }` or 404 |
| `POST /vault` | Own | `{ "vault_id": ULID, "wrappers": [Wrapper] }` → 201; 409 `ALREADY_EXISTS` if one exists |
| `PUT /vault/wrappers/{id}` | Own | Wrapper → Wrapper |
| `DELETE /vault/wrappers/{id}` | Own | → 204 (the last wrapper cannot be deleted while records exist) |
| `POST /vault/records` | Own | `{ "vault_id"?, "records": [Record] }` (≤ 50) → 204. `vault_id` names the vault the records are sealed for; if the actor's vault is another one, `VAULT_REPLACED` and nothing is stored. Clients SHOULD send it, and forget their vault key on `VAULT_REPLACED` or `NOT_FOUND` |
| `GET /vault/records` | Own | `?after=<id>&limit` (≤ 500) → `{ "items": [Record], "next" }` |
| `DELETE /vault` | Own, core sensitive action (core §6.6) | → 204 |

When a revocation (§4.2.7) names the approver key of the actor's vault, the vault is **frozen**:
`POST /vault/records` answers `VAULT_REPLACED`, while its records and wrappers can still be read.

Creating and replacing wrappers is not a sensitive action (wrappers only add ways to unlock a
key the caller already holds). Deleting the vault is.
