<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 4.13 Threat model

Protected against:

- **A passive host or a breach of its storage.** The host and anyone with its database see
  metadata (§3.4) but no content, attachments or reaction emoji, past or future.
- **Outsiders and network attackers.** TLS plus E2EE; tokens are per session.
- **Removed members.** After the removal commit they cannot derive new keys, and the host stops
  serving them content immediately (before the commit).
- **Forgery by members or the host.** Content carries the author's polyproto signature; MLS
  authenticates handshake and key-share messages; credentials are bound to ID-Certs. The host cannot
  pass one message off as the edit of another, nor a message of another channel off as one of this
  channel (§2.9.3).
- **Tampering with reports.** Reports verify against the author's signature.
- **A foreign server impersonating a member.** It cannot produce an ID-Cert for an actor of
  another home server (core §4.1).

- **A host redirecting a channel.** It cannot have a DM encrypted for a community, or a private
  channel for a public one, by naming another group, nor ask for a DM's old keys on behalf of a
  community's member (§4.3.9, §4.6.4). It can change a channel's permissions; the channel then no
  longer shows as private, and what was written while it did is not sent (§4.3.9).
- **A host adding a person to a DM.** Clients send nothing in a DM's group while someone is in it
  who is not in the DM (§4.3.9). The people of a 1:1 DM are fixed; a change of a group DM shows in
  the chat.
- **A host adding a hidden person to a community.** Whoever can decrypt a community's chats is
  shown in the member list, even if the host leaves them out of its own. While the host says that
  such a person is no member, clients send nothing in the group and say who it is (§4.3.10).

Not protected against:

- **An actively malicious host adding members.** The host is authoritative for community
  membership, roles and permissions. It can add an actor it controls (e.g. an account on its own
  domain) to a community, and member clients will add that actor's devices. Such a member is
  visible in the member list (§4.3.10), and it receives only history keys that online devices share
  with it. The host can give such a member a role that opens private channels, or show different
  lists to different people. E2EE in communities therefore protects mainly against passive
  hosts and breaches, and against hosts that are unwilling to be caught.
- **A member in a private channel's group without permission.** A host can put a device of a listed
  member into the group of a private channel that this member may not see, and they can then read
  it. Clients check that everyone in the group is a member of the community, not that they may see
  the channel. An application SHOULD therefore show who is in a private channel's group, taken
  from the group and not from the host's permissions, so that users can see such a member. Unlike
  a role, this leaves no trace in the permissions.
- **A malicious home server against its own users, partly.** It can issue a session for one
  of its users (forge a session) but not an approval (§4.2.7): the session gets no keys until
  one of the user's devices approves it, and the user sees the new-sign-in notice on every
  device (and by email). Remaining trust in the home server and identity provider:
  - *Reset.* The server's session can make itself a new root (start fresh). Members accept a
    newer root, so it then gets everything new; the user's devices drop to the waiting screen
    and contacts see "started fresh". It is detected, not prevented.
  - *First device and migration.* An actor without a root trusts whichever device publishes
    one first (trust on first use); while a user's devices predate approvals, the server can
    get there first.
  - *Sign-in labels.* How a session signed in (§6.3.4) comes from the server; the labels are
    informational only. Approvals are bound by the link proof or the comparison code (§4.2.7),
    which the server cannot forge: a six-digit code holds against one guess in a million per
    round, and a waiting device answers at most 3 rounds per run.
  - *The prompt.* A user who approves without comparing the code with the device in their hand
    (clients show it on both screens) can still approve the wrong device.
  - *The identity provider and step-up.* The sensitive-action confirmation (core §6.6) is done
    by the identity provider, which a malicious server runs.
  - *Hiding devices.* The server can withhold statements or `device.add`; that keeps devices out
    (denial of service) but cannot add one.
  - *Slipping a device in.* A server that is also the host can put a session it made into a
    group. Members do not encrypt to it (§4.2.7): they stop sending there and tell the user. That
    is a denial of service, and visible. Clients without this check still send.
  - *Writing as the user.* It can sign messages with a session it made. If its accomplice is in the
    channel, they are encrypted properly, but clients mark them as sent from a device that isn't approved
    (§4.8.3). It can avoid that mark together with the channel's host, which dates messages: by a date from
    before the first root, or from before a device was signed out. Alone, by not answering or with a new
    root, it gets the mild mark instead. To somebody who never saw the author's root it can also say
    that there are no approvals, or show a root of its own dated after the message: then the message
    counts as verified (trust on first use, §4.8.3). To others it is never shown as verified while it is
    not known to be approved. A host
    alone can only date a message of a signed-out device late, which gives it a mark it does not deserve.
    Reactions carry no mark.
  - *Members from before approvals.* A device that was in a group when a client first ran with
    these checks stays accepted there until the client sees the first root of its actor.
  - *Metadata.* The server sees the statements: which sessions approved which.
- **A lost or stolen device.** A signed revocation takes away what its key can approve, with every
  member that has it, and replacing the backup key takes away what its copy of `VK` can. What stays:
  - *With a cooperating server.* Whoever has a device's key **and** the home server can revoke the
    user's other devices, make them disputed or start fresh. Contacts that already have the user's
    revocation keep it; those the attacker reaches first follow the attacker. It is not silent: the
    user's devices are signed out, or sending stops with the user's name.
  - *Withholding.* A contact, or a contact's new device, that nobody gave the revocation believes
    the old statements. One that was told by message stops until the provider has answered, and longer
    only if the provider hides an approval it showed before; a provider that just leaves the
    revocation out is believed after that, as it cannot be told from a thief's message.
  - *A pause.* With the key alone, a thief can stop a contact's messages once, until the user's
    provider has answered. With the provider's help, by more revocations than are kept, until the user
    revokes the device or starts fresh.
  - *Vault key and session.* Whoever has `VK` and a signed-in session can approve that session. That
    is how recovery works.
  - *The past.* What the device could read, downloaded backup records included, stays readable to
    whoever has it. A session that ended by itself keeps its key's power until the next revocation.
- **What the provider and host learn from a DM request (v0.2).**
  - *Recipient's provider.* The item names the sender, the host and the channel, and carries the
    sealed first message. It cannot open it (the private key is shared only among the
    recipient's devices, §4.3.8). It learns whether the recipient accepted, ignored, blocked or
    reported the request, because those are calls to it, as it learns every block (§5.6).
  - *Sender's host (the sender's provider).* It learns the request exists. It does not learn
    that it was delivered, read, ignored or blocked: the recipient's client does not contact it
    for a request. It learns that the recipient accepted when the recipient calls `POST
    /dms/{cid}/accept`, and sees the recipient's devices only then, when the group adds them.
  - *The sender* never learns more than the host does, and sees "waiting for an answer".
  - *Device list.* A request claims no key package and requests no device list. The public
    request key's statement names one approved session and the ID-Cert serial of the signer, and
    the actor's approval statements are public anyway (§5.10.7).
  - *A forged request.* Anyone can seal to a request key, so the payload is signed by a device
    ID-Cert and shown as unverified until accept. A sender can still lie about its display name
    (checked against the profile only after accept). A sender that is a foreign server's
    account can send at most the rate limits of §7 per server.
  - *Skip rules.* A remote server cannot skip the request by claiming consent: only state the
    recipient's provider holds counts. A provider that wants to expose its users to every
    request can set `dm_from: anyone` itself; that is the recipient's setting, not the server's.
  - *Compromised request key.* Whoever holds it reads the unaccepted requests sealed to that key;
    rotation (§4.3.8) limits this to requests before the rotation.
- **Members.** Any member who can read a channel can copy its content. In public communities,
  anyone who may join can read the history (with `READ_MESSAGE_HISTORY`).
- **`READ_MESSAGE_HISTORY` between members of one scope.** Enforced by the host's routing, not
  cryptography (§4.6.3).
- **Metadata.** Who talks where and when, sizes, membership, names of communities and channels.
- **What a host learns from emoji used outside their community (v0.2, §2.16.6).**
  - *That there is one, not which.* The host of the conversation sees attachments of the padded sizes,
    and how many. A reaction with an attachment is one with an emoji from outside. As the images of
    emoji are public, the padded size tells it that the emoji is one of those in that range; for a
    large or animated one these may be few.
  - *Who joined a reaction* was visible before, by the tag.
  - *By time.* The host of the emoji's community sees its members fetch images. If it also hosts the
    conversation, or works with its host, an image that is fetched just before a picture is uploaded
    gives the emoji away. Clients avoid that by fetching the images when they show the choice.
  - *Readers.* The host of the emoji's community learns nothing about who reads or when. The host of
    the conversation sees who fetches the blob, as with any attachment.
  - *Equal pictures.* Clients keep pictures by their `digest` and do not fetch one twice. A reader who
    fetches one blob and then not another shows the host of the conversation that both are probably
    the same emoji, although each upload is encrypted on its own.
  - *Readers of the message* learn the emoji's id and picture, and so that the sender could see that
    community. They are not told which community it is.
- **Compromised devices.** A compromised device reads everything its actor can read, until it
  is revoked and removed. Post-compromise security applies to new epochs after it is removed.
- **Lost history.** If all of an actor's devices are lost and the vault cannot be unlocked,
  their old history is gone unless other members share it again.
