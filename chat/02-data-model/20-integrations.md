<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.20 Integrations: webhooks and bot commands (v0.2)

Two ways for programs to take part in a community. A *webhook* lets a program that is not a
chat client post into one channel with a secret URL. A *bot command* lets members call a bot
(§4.12) with `/name`. They differ in what the host can see: a webhook message is plaintext to
the host (§2.20.1), a command is an ordinary end-to-end encrypted message (§2.20.4).

#### 2.20.1 Webhooks

A webhook belongs to one text channel of a community (not to a DM, a forum or a category).

```json
{
  "id": ULID, "community_id": ULID, "channel_id": ULID,
  "name": "CI", "avatar_url": "https://ci.example/logo.png"?,
  "created_by": FID, "created_at": 1764723600000
}
```

- `name`: 1 to 80 characters (§1.4). It is the name shown as the author, unless a post gives a
  `username`.
- `avatar_url`: an `https` URL of at most 512 bytes, optional. A client shows it as the
  author's picture and MUST NOT fetch it through anything but its usual image path (it SHOULD
  proxy or skip it where fetching would reveal the user's address).
- Creating, renaming and deleting needs `MANAGE_WEBHOOKS` (bit 30, §2.5.1; community scope) in
  the community, and `VIEW_CHANNEL` in the webhook's channel. Members with both see the
  webhook; others cannot: it is left out of the list and of the `webhook.*` events, and changing or
  deleting it answers `NOT_FOUND`.
- At most 15 webhooks per channel and 100 per community.
- The host returns the secret *token* once, when the webhook is created, as part of the
  *execute URL* `{base}/webhooks/{id}/{token}`. The token is 32 random bytes, b64u. The host
  stores only its SHA-256 hash, so it cannot show it again; to get a new one the owner of the
  webhook deletes it and makes another. Deleting stops the token at once.
- Deleting a channel or the community deletes its webhooks. Deleting a webhook does not delete
  the messages it posted.

#### 2.20.2 Webhook messages are not encrypted

The poster is a program without a chat device, so it has no MLS keys and cannot sign or encrypt
a message. **Webhook messages are plaintext to the host**: the host stores `content`, the
chosen name and avatar as sent, and delivers them to the channel's viewers. Anything posted
through a webhook is readable by the host operator (and, on a federated community, by the
host only; other servers receive it as an ordinary event).

A webhook message is a distinct kind of message. Its `kind` is `webhook`, and it has no
`ciphertext`, `nonce`, `signature` or `group_id` (they are empty strings, `epoch` is 0). In
place of them it carries:

```json
{
  "id": ULID, "channel_id": ULID, "kind": "webhook", "created_at": 1764723600000,
  "author": "webhook:01JE...",
  "webhook": { "id": ULID, "name": "CI", "avatar_url": URL?,
               "content": "Build **passed**" }
}
```

`webhook.name` and `webhook.avatar_url` are the name and picture to show: the post's
`username` and `avatar_url` where given, otherwise those of the webhook. `author` is
`webhook:` and the webhook's id; it is never a FID, and clients MUST NOT treat it as an actor
(no profile, no DM). A message can be replied to, reacted to and pinned like any other (the
reply and the reaction are the replier's own encrypted envelopes), and a member with
`MANAGE_MESSAGES` can delete it.

A client MUST label every webhook message so that it cannot be taken for an encrypted one: for
example a "Webhook" badge and the text "not encrypted" in a tooltip or beside the time. A
client that does not know `kind: "webhook"` MUST NOT show the message as if it were
encrypted content. Webhook messages have no `mention_hints`: they notify nobody and mentions
in `content` render as plain text.

`content` is Markdown as for ordinary messages (§2.9.6), 1 to 4000 characters. Embeds,
attachments and stickers are not available to webhooks in v0.2.

Slow mode, timeouts and auto-moderation rules (§2.13 to §2.15) do not apply to webhooks: the
webhook's own rate limit (§7) does. The history rule (§3.4) applies as usual.

#### 2.20.3 Bot commands

A bot (§4.12) that is a member of a community registers the commands it understands in that
community:

```json
{
  "name": "roll",
  "description": "Roll dice",
  "options": [
    { "name": "sides", "description": "Number of sides", "type": "number", "required": false }
  ]
}
```

- `name`: 1 to 32 characters of `a-z`, `0-9`, `_` and `-`. A command name is unique per bot
  and community; two bots may use the same name (the user picks the bot).
- `description`: 1 to 100 characters.
- `options`: at most 10, each with a `name` (same rules as a command name, unique in the
  command), `description` (1 to 100 characters), `type` (`string`, `number`, `user` or
  `channel`) and `required` (default `false`; required options come first).
- A bot has at most 100 commands per community. A bot replaces its whole set at once.

The host stores commands as plaintext metadata (like role names). A bot's commands are not listed once
it has left or been removed from the community (clients drop them on the member event). Members of the community, including members
from other servers, list the commands of all bots there (§5.19.2).

#### 2.20.4 Invoking a command

No server executes anything. A member sends a normal `message` envelope (§2.9.1), encrypted to
the channel group like any message, whose `body` (§2.9.2) has the extra member `command`:

```json
{ "text": "/roll sides:20", "format": "markdown",
  "command": { "bot": "dicebot@example.org", "name": "roll",
               "options": { "sides": 20 } } }
```

| Field | Notes |
|---|---|
| `command.bot` | FID of the bot that should answer. |
| `command.name` | A command name as in §2.20.3. |
| `command.options` | Object of option name to value: a string, a number, a FID (type `user`) or a channel ULID (type `channel`). Absent options are left out. |
| `text` | A fallback for clients that do not know commands: `/name` followed by `key:value` pairs. |

A client renders such a message as "/name used by *author*" (with the options if wanted), not
as the plain text. The bot is a member of the group, decrypts the message like any other and
answers with a normal message (optionally a reply, `reply_to` the invocation). The host only
relays the envelope, so it sees neither the command nor its options. Receivers MUST NOT trust
`command.bot` for anything but routing: only the bot named there acts on it, and a bot MUST
validate the options itself. v0.2 has no interactions, buttons or select menus.
