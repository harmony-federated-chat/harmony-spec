<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.5 Multi-device

A new device (new session after login) becomes a member everywhere without user action:

1. It generates its MLS key, credential and key packages and uploads them to its provider.
2. Its provider adds it to the actor's device list and emits `device.add` to the actor's other
   devices. It waits for approval (§4.2.7) unless it is the actor's first device. Once
   approved, the provider leases an online device in the personal group to add it, or the new
   device joins the personal group by external commit.
3. It reads its space list (`GET /me/spaces`, §5.13), connects to each host, and joins every
   group it is entitled to by external commit (or is added by a reconciling device that saw it
   in `D(g)`).
4. It obtains history keys:
   - From the vault, if it can unlock it (§4.9). This is immediate.
   - From its own other devices: when a device of the personal group sees a new device join
     the personal group, it sends `device_sync` messages (§4.6.5) with all history keys it holds
     and the vault key. Devices MUST do this automatically, without prompting.
   - Otherwise through normal history requests (§4.6.4).

The core `NEW_SESSION` event (core §6.11) and `device.add` are shown on existing devices as a
"New sign-in on <client_hint>" notice with the time and how it signed in (browser, another
device's code, a new-device link, an administrator's login link) and a "This wasn't me" action,
which revokes the session (core §6.4.1) and retires it on every host (§5.10.6). For an
unapproved session the notice is the approval prompt (§4.2.7). Providers that send email SHOULD
also notify the user of every new sign-in by email.
