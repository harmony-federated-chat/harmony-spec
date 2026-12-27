<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.19 Custom status and activities (v0.2)

Presence (§2.10) says whether somebody is around. v0.2 adds two things people write
themselves: a *custom status* (a short text with an emoji) and an *activity* ("Playing …").
Both are shown next to the presence of the actor, to the same people.

#### 2.19.1 Status choices

The four choices of §2.10 are all there is: `online`, `idle` (shown as "away"), `dnd` ("do not
disturb") and `invisible` (others see `offline`). A client sets them with `presence.set` (§6.5);
the host derives the actor's status from its connections as before. v0.2 adds no new value.
`dnd` is a signal to other people and clients only; it does not change what the host delivers.

#### 2.19.2 Custom status and activity

```json
{
  "custom": { "emoji": Emoji?, "text": "Out for lunch"?, "expires_at": 1764723600000? },
  "activity": { "kind": "playing", "text": "Chess" }
}
```

Both members of the object are optional; the whole value is the actor's `Status` on one host.

- **Custom status.** At least one of `emoji` and `text`. `text` is 1 to 128 characters (§1.4,
  trimmed). `expires_at` (ms since the epoch) is optional: the host clears the custom status
  when that time passes, and a client MUST NOT show one that is past. Without it the status
  stays until the actor clears it. `expires_at` must be in the future and at most 7 days away.
  Clients offer 30 minutes, 1 hour, 4 hours, "today" (until the end of the actor's local day) and
  "never" and compute `expires_at` themselves.
- **Emoji.** Either `{ "unicode": "🙂" }` (one emoji sequence, at most 32 bytes in UTF-8) or
  `{ "custom": { "community_id": ULID, "id": ULID, "name": string } }`, an emoji of a community
  of this host that the actor is a member of (§2.16; the host checks that it exists and the
  actor is a member, `VALIDATION_FAILED` otherwise, with `details.field` `"emoji"`). The picture
  is public on the community's host, so viewers who are not members of the community may see it;
  a viewer shows `:name:` only when the picture cannot be fetched, for example because the emoji
  was deleted since. A client MUST NOT fetch an image from anywhere but the community's host, which
  is the host whose status names the emoji; it MUST refuse a `community_id` that is not a ULID
  before fetching anything.
- **Activity.** `kind` is one of `playing`, `listening`, `watching` and `working_on`; `text` is
  1 to 128 characters. A client renders it as "Playing Chess", "Listening to …", "Watching …"
  and "Working on …". There is one activity at a time and it has no expiry; the actor clears it.
  Harmony does not detect activities: the actor types them.

#### 2.19.3 Where it lives and who sees it

Each host stores the `Status` of the actors that use it, like read-receipt settings (§2.10.1):
a client sends a change to every host it uses (`PUT /me/status`, §5.18) and again to a host it
connects to later. A host takes only emoji of its own communities: a client sends a
host that does not know the emoji the status without it, with `:name:` as the `text` if there
was none. Of two hosts' statuses of one actor that differ only by that (the same activity and
`expires_at`, and the same `text` or `:name:`), a client shows the one with the emoji. A client
that connects to a host whose status of its actor differs from the home server's only by having
the emoji leaves it as it is. The status of an actor of another server (a guest of this host) is stored by
this host in the same way; hosts do not exchange it with each other, so there is nothing new
between servers. Whoever may see an actor's presence on a host sees the status of that host.

The host adds the status to the actor's presence entry when the actor is not `offline`:

```json
{ "fid": "alice@example.org", "status": "online",
  "custom_status": { "emoji": { "unicode": "🙂" }, "text": "Out for lunch", "expires_at": 1764723600000 },
  "activity": { "kind": "playing", "text": "Chess" } }
```

Absent fields mean none. An `invisible` or disconnected actor shows neither (the entry is the
`offline` one of §2.10), so hiding is complete. The host keeps the stored status meanwhile.

**Changes and expiry.** On a change the host sends `presence.update` with the new fields to the
usual recipients and `status.update` (§6.3.4, the full stored `Status`, also when the actor is
invisible) to the actor's own devices. When `expires_at` passes, the host's housekeeping
removes the custom status and sends the same two events; reads and snapshots never return an
expired one, so the delay of the housekeeping is invisible.

**What the host sees (§3.4).** Everything: custom status and activity are plaintext, like
presence. They are not end-to-end encrypted, because the host must show them to people who have
not exchanged keys with the actor. Clients should say so in the editor.
