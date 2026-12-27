<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.14 Labels and identifiers

| Item | Value |
|---|---|
| MLS ciphersuite | `0x004F` (provisional) |
| Group context extension | `0xF4A1` `harmony_group` |
| Credential type | `0xF4A2` `harmony_idcert` |
| Exporter label | `harmony-chat.v0 history` (context empty, 32 bytes) |
| HKDF info, channel key | `harmony-chat.v0 channel` `0x00` channel id |
| HKDF info, reaction tag | `harmony-chat.v0 reaction` |
| HKDF info, identity backup | `harmony-chat.v0 identity backup` |
| Vault HKDF salt | `harmony-chat.v0 vault` |
| Vault PRF salt input | `harmony-chat.v0 vault prf` |
| HKDF info, vault approver key | `harmony-chat.v0 approval ed25519`, `harmony-chat.v0 approval ml-dsa` |
| Signed object contexts | `harmony-chat.v0.envelope`, `.content`, `.credential`, `.group`, `.scope`, `.aad`, `.app`, `.vault-record`, `.device-approval`, `.device-revocation`, `.profile` (§2.11.7); persona certificates: `harmony.persona.v0` (§2.6) |
