<!--
SPDX-FileCopyrightText: 2026 Harmony contributors
SPDX-License-Identifier: CC-BY-4.0
-->

# Harmony specifications

Specifications for Harmony's polyproto extensions. Each document is versioned on its own and
builds on polyproto-core v1.0-beta.16. Specification texts are licensed CC-BY-4.0.

## This repository

The `harmony-chat` extension specification: [harmony-chat.md](harmony-chat.md) is the index; the parts are in
[chat/](chat/). The `harmony-voice` extension (voice channels, calls, video and screen sharing) builds on
it: [harmony-voice.md](harmony-voice.md) is the index; the parts are in [voice/](voice/). Part of the [harmony-federated-chat](https://github.com/harmony-federated-chat) organisation.

- `markdown-vectors.json` holds the test vectors of the Markdown subset (chat spec §2.9.6). The
  [harmony](https://github.com/harmony-federated-chat/harmony) repository keeps a copy at
  `docs/spec/markdown-vectors.json` because `harmony-markdown`'s tests read it. Change the file here first,
  then copy it there.
- The implementation notes on polyproto core (how Harmony reads ambiguities) are not here: they are in harmony's
  `docs/spec-notes.md`, next to the code that follows them.
- CI runs `reuse lint` and checks that the Markdown links between the parts resolve and the vectors parse.

Other repositories: [harmony](https://github.com/harmony-federated-chat/harmony),
[harmony-desktop](https://github.com/harmony-federated-chat/harmony-desktop),
[harmony-web](https://github.com/harmony-federated-chat/harmony-web),
[harmony-deploy](https://github.com/harmony-federated-chat/harmony-deploy),
[harmony-design](https://github.com/harmony-federated-chat/harmony-design).
