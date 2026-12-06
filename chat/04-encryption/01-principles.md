<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

## 4. Encryption

### 4.1 Principles

1. All message content, edits, reactions and attachments are end-to-end encrypted, in DMs and
   in every community channel. There is no unencrypted channel type.
2. Trust comes from polyproto ID-Certs. Every device's MLS credential is bound to its session
   ID-Cert (§4.2.4), which its home server certified. Clients never ask users to verify devices
   or keys. New devices are announced through core new-session visibility (core §6.11).
3. MLS (RFC 9420) manages group membership and produces fresh secrets. Stored content is
   encrypted under history keys derived from the MLS exporter (§4.6), so that content stays
   readable after epochs pass, and so that later members and new devices can be given access.
4. The host is a delivery service: it stores and orders handshake messages, ciphertext and key
   packages. It never holds a private key, epoch secret or history key, and is never an MLS
   member.
5. Users never see a decryption error. Missing keys are fetched automatically (§4.10).
