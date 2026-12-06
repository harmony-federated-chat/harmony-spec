<!-- SPDX-FileCopyrightText: 2026 Harmony contributors -->
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

Part of the [harmony-chat specification](../../harmony-chat.md).

### 2.6 Members

```json
{
  "community_id": "01JE7R2V...",
  "fid": "bob@other.example",
  "nick": "Bobby",
  "roles": ["01JE7R4B..."],
  "joined_at": 1764720000000,
  "persona": null
}
```

| Field | Type | Notes |
|---|---|---|
| `fid` | FID | Members can come from any polyproto server (§3.2). |
| `nick` | string? | 1–32 characters. |
| `roles` | ULID[] | Excludes `@everyone`. |
| `joined_at` | ts | Used by the history rule (§3.4). |
| `persona` | PersonaCert? | The persona the member presents in this community (core §8), or `null` for the root identity. See below. |

**Personas.** A member may present a persona (core §3.4, §8) instead of the root identity in one
community. `persona` is a persona certificate: `{ "statement": {...}, "signature": b64u }` where
the statement is `{ "context": "harmony.persona.v0", "fid", "pid", "session_id", "cert_serial",
"scope": "chat:<community id>", "profile": { "display_name"?, "bio"?, "avatar"?, "banner"? }, "issued_at",
"expires_at" }` (`expires_at` and `banner` are new in v0.2, see §2.11.4)
and the signature is the hybrid Ed25519 + ML-DSA-87 signature (§4.2.6) of the session key named
by `session_id` and `cert_serial` over the JCS bytes of the statement. `pid` is never `root`. The
`scope` binds the certificate to one community, so it cannot be replayed elsewhere, and it carries
the display data, so a reader needs nothing from the member's home server and learns nothing
about the member's other personas. Clients MUST verify the certificate (signature with the
ID-Cert of the named session, current status per core §9.5) before showing the persona's name and
avatar, and show the root identity (nickname or profile) otherwise. The `fid` stays visible in
the member's details: the root identity cannot be hidden (core §8.1), and moderation, bans and
roles apply to it. `nick` takes precedence over the persona's display name when set. (v0.2) A
certificate past its `expires_at` is not shown and the member appears as the root identity;
§2.11 has the full rules, including personas in DMs.

Bans: `{ "fid": FID, "reason": string?, "banned_by": FID, "created_at": ts }`. A banned actor
cannot accept invites and is removed from the community when banned.
