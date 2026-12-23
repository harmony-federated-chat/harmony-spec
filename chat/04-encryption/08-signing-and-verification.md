<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.8 Signing and verification

Every envelope carries two polyproto signatures by the sending session's identity key (core
§9.4): an outer one the host can verify, and an inner one inside the ciphertext.

#### 4.8.1 Outer signature

`signature` in the envelope is a hybrid signature (§4.2.6) over the JCS of:

```json
{
  "context": "harmony-chat.v0.envelope",
  "channel_id": "...", "kind": "...", "target_id": null,
  "author": "...", "session_id": "...", "cert_serial": "...",
  "group_id": "...", "epoch": 17, "nonce": "...",
  "ciphertext_sha256": "<b64u SHA-256 of the ciphertext bytes>",
  "client_ref": "...", "client_ts": 0,
  "attachment_ids": [], "mention_hints": null, "reaction_tag": null
}
```

All fields MUST be present (with `null` where empty). The host MUST verify it per core §9.5.1
before accepting the envelope, and MUST only accept envelopes whose evaluation result is
`currentVerified` (core §9.5.3), with one exception: a session in the availability profile (core
§11.2.3, §9.3) may send a message, which the host accepts as `degradedContinuity` after committing
the resolution record of core §11.4, and resolves by core §11.4 when the author's home server can
be reached again.

Content still in the `degradedContinuity` state stays on the host that accepted it: that host
serves it to its own clients, marked as such, and MUST NOT pass it to another host (for example
in re-signing batches or `messages.p2mb`, §8.3) until it is resolved to `currentVerified`. The one exception is a community move (§8.7.3): the
content moves with the community, still marked, and the new host takes over the resolution (core
§11.4). A message whose resolution stays `degradedContinuity` for good (the home server is lost)
is therefore never re-signed or exported in `messages.p2mb`.

The outer signature satisfies core §9.5.1 (servers verify message signatures) and makes
re-signing on migration possible without decrypting (§8).

#### 4.8.2 Inner signature

The encrypted plaintext is `{ "payload": P, "signature": S }` where `S` is a hybrid signature (§4.2.6) by the same
identity key over JCS(`P`), and `P` is:

```json
{
  "context": "harmony-chat.v0.content",
  "channel_id": "...", "kind": "message", "target_id": null,
  "author": "...", "session_id": "...", "cert_serial": "...",
  "client_ref": "...", "client_ts": 0,
  "body": { }
}
```

Receivers MUST check that `P`'s `channel_id`, `kind`, `target_id`, `author`, `session_id`,
`cert_serial`, `client_ref` and `client_ts` equal the envelope's, and that `S` verifies with the
ID-Cert identified by `author`, `session_id` and `cert_serial`. The inner signature is what makes
moderation reports verifiable (§4.11): it proves the author wrote exactly this content for
this channel.

#### 4.8.3 Verification states

Clients evaluate each envelope to one core §9.5.3 state, using both signatures and the
certificate cache (core §9.6, §9.7):

| State | Client behaviour |
|---|---|
| `currentVerified` | Show normally. |
| `historicallyVerified` | Show normally (old messages; the author's cert may have expired since). |
| `rejected` | Do not show the message. Log it locally. Hosts should never relay such content. |
| `revoked` | Show only if `created_at` is before the revocation time (as `historicallyVerified`); otherwise do not show. |
| `degradedContinuity` | Show, visibly marked as not yet verified (sent while the author's home server was unreachable, core §11.2.3). Update the marking when the host reports the resolution (`message.verification`, §6). |

A signature check that cannot be done yet
(cert fetch failing) is retried per core §9.6 and the message is held in the pending state
(§4.10) until a final state is known.

**The device.** A valid certificate says only that the author's home server vouches for the session.
Clients MUST also check that the session and its identity key were approved by the author (§4.2.7) when
the message was sent, by `created_at`, or `client_ts` where the host gives none. This also holds for
edits; of a message and its latest edit the worse result counts. The result is one of:

| Result | Client behaviour |
|---|---|
| approved | As the table above says. |
| unapproved | Show, visibly marked ("Sent from a device that isn't approved"), and never as verified. |
| not known | Show, not as verified. No mark for the first minute, so that nothing flashes; then a mild one ("Couldn't check this device yet") that goes when the answer comes. |

Such a message is not hidden: a host or provider that withholds statements could otherwise silence people.

A device counts as approved for a message if one of these holds:

- it is this device, or it is approved now;
- the author has no root, and the client never saw one (an older server, a bot). Once a root was
  pinned, statements without one, or with an older one, count as withheld: the pin decides;
- the message is from before the first root of the author that this client saw: from before the
  author had approvals;
- it is from between that root and the one in force, and the device was approved under an earlier root
  that this client saw, until the message was sent. A client keeps with the pin (§4.2.7) the date of
  the first root and the devices that lost their approval by a revocation or a new root, with the date
  of that; it may limit them to the 500 latest. Of another device the result is *not known*, not
  *unapproved*: the client may not have looked at the author in between, and a fresh start must not
  accuse the author's old devices. A client that never saw the earlier root cannot tell, and takes
  the message for one from before the approvals;
- it was approved when it sent and signed out later: it is approved if the revocations dated after the
  message are left out. As clocks differ, a revocation up to an hour older than the message is left
  out, too.

The result is *not known* while the provider has not answered, and for a key that is disputed or doubted
because of a message (§4.2.7). A client that limits what it keeps or evaluates MUST take what it dropped
or left out for *not known* as well. A mark that is shown goes only when all that was shown under
the message's ID is known to be approved: IDs are not signed, and a host can show a forgery and a good
message under the same one. Before a client says *unapproved*, it MUST have the provider's answer to a
question asked after the message was sent: a device approved a moment ago is missing in an older copy.

Checking MUST NOT hold up a message, and SHOULD cost little: a device in the pin, or in a copy of
the statements, needs no question; there is one question at a time for each author, whatever the number of
their messages; and the pauses grow while a provider does not answer. An answer that is out of date goes
on counting until the next one is there.

The mark belongs wherever the text of a message is shown, such as in the list of pins.
