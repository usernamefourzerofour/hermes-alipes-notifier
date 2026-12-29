# Hermes Alipes Notifier

The Hermes plugin for [Alipes](https://github.com/usernamefourzerofour/Alipes): a fork of
[Hermes Conduit Notifier](https://github.com/kaishi00/hermes-conduit-notifier) (MIT), kept close to it so its fixes
still merge. It installs under the same name, `conduit_push`, and updates from this repository.

What differs: this is a smaller plugin. Workstreams, Pulse, guests, Studio, pages and artifacts, the inbox and feeds, the
code workspace, photo search, rooms with other people's agents, computer control, event routes, cards and boards, pet
lines, predictions and reactions are gone; [SCOPE.md](SCOPE.md) says what goes and what stays. The rest of this page is the
original's, about what stays, and names its apps. The push relay is still the original's (`push.milim.dev`).

A host that already has the original switches to this one with:

```bash
hermes plugins install usernamefourzerofour/hermes-alipes-notifier --enable --force
hermes gateway restart
```

---

[![iPhone app](https://img.shields.io/badge/iPhone-Hermes_Conduit-blue)](https://github.com/kaishi00/hermes-conduit)
[![Desktop](https://img.shields.io/badge/Desktop-Mac_%C2%B7_Windows_%C2%B7_Linux-blue)](https://github.com/kaishi00/hermes-conduit-desktop)
[![Website](https://img.shields.io/badge/Website-hermesconduit.app-blue)](https://hermesconduit.app)
[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/agrias)

Hermes Conduit Notifier is the open-source Hermes plugin that connects a Hermes host to the [Hermes Conduit](https://github.com/kaishi00/hermes-conduit) iPhone, iPad and Apple Watch app. [Conduit for desktop](https://github.com/kaishi00/hermes-conduit-desktop) on Mac, Windows and Linux uses it too. It started as the notification sender and now carries most of what Conduit needs from the host:

- **Notifications and calls**: approval, input, reply, failure and background-task notifications, Hermes calling you (CallKit on the phone and Watch), and Lock Screen progress while a turn runs, all delivered through the Conduit push relay in [`relay/`](relay/), end-to-end encrypted where APNs allows.
- **Live voice**: single-use Gemini Live tokens, temporary Qwen Live credentials, GPT-Live sessions on the host's ChatGPT subscription or API key, Grok Live relayed with the host's xAI sign-in, Local Live and Classic voice through your own speech server, voice web lookups, memory and personality for voice, saved call transcripts, and your dictation words and corrections, which Hermes' own speech to text reads on every recording.
- **Apple Watch**: short-lived grants that let a Watch call run lookups and Hermes jobs, answer what Hermes waits on in a call from Hermes, and stream GPT-Live, Grok and Local Live audio, through the relay, sealed end to end.
- **Phone data the user opts into**: Apple Health, location, maps, calendar, reminders, Focus, phone status, contacts, alarms and the Shortcuts Hermes may run, sent by the phone straight to this host and sealed end to end, with the `conduit_health`, `conduit_location`, `conduit_maps`, `conduit_calendar`, `conduit_phone` and `conduit_contacts` tools for the agent.
- **Conduit extras**: group chats between your own bots, group pictures, chat takeover, cron notification settings, Conduit settings the agent can change, and one-tap pairing and updates from the app.

Every route sits behind the Hermes dashboard's own auth. The plugin holds no Apple Push Notification service key and no dashboard credentials: Apple credentials stay on the push relay, so self-hosted users never need to copy a shared signing key onto their gateway, and provider keys and sign-ins never leave this host. What each party can see is in the [privacy policy](https://kaishi00.github.io/hermes-conduit-notifier/privacy/).

## Install

Run these commands on the machine where Hermes is installed:

```bash
hermes plugins install usernamefourzerofour/hermes-alipes-notifier --enable
hermes gateway restart
```

The plugin follows the current Hermes release, and every change is checked
against Hermes' own install scan. A Hermes from before v0.21.6 (the
date-numbered releases, v2026.9.24 and older) has an older scan that reads
the plugin's test fixtures as live code, and it refuses the install as
dangerous or asks you to confirm it. Run `hermes update` first, then install.

An update from Conduit that the scan holds for confirmation (a caution
verdict) shows the scan's top findings and an Update Anyway button, which
accepts that verdict for this update only. A dangerous verdict can't be
accepted: update Hermes on the host, then update the plugin again.

In Hermes Conduit, open **Settings > Notifications**, enable notifications, and create a pairing code. Claim it from the matching Hermes profile:

```bash
hermes conduit-push pair XXXXX-XXXXX
```

Pair additional profiles independently. Turn the plugin on for the profile,
restart the main gateway, whose copy of the plugin links the profile to it,
then restart the profile's own gateway if it runs one, so its chats load it:

```bash
hermes -p coder plugins enable conduit_push
hermes gateway restart
hermes -p coder gateway restart
hermes -p coder conduit-push pair YYYYY-YYYYY
```

`plugins enable` finds only a plugin in the profile's own `plugins/` folder.
A profile made without `--clone` has none until the dashboard links it, which
it does only for a profile that turned the plugin on, so for such a profile
add `conduit_push` to `plugins.enabled` in its `config.yaml` instead (and take it
out of `plugins.disabled` if it is there), then
restart as above. Until then Hermes answers that profile's plugin requests
with "Plugin not found", and Conduit says so on the screen that asked.

Conduit can do this for you (plugin 0.181.0+): a bot made with Conduit's New
Bot gets the plugin turned on, and Edit Bot shows Turn On for a bot that has
it off. The dashboard links the profile to the main install and runs `hermes
-p <name> plugins enable conduit_push` for it (`POST
/api/plugins/conduit_push/profiles/plugin`). Hermes' enable has the running
gateway load the plugin, so no restart is needed.

A profile's chats load plugins from that profile's own `plugins/` folder
only, so with plugin 0.122.2+ the dashboard links every profile that turns
the plugin on (lists it in `plugins.enabled`; a config with no list turns no
plugin on, and its profile is left alone) to the main install
(`~/.hermes/plugins/conduit_push`) when it
starts, and again when Conduit updates the plugin; the main gateway does
the same when it loads the plugin. Every profile then runs the version you
updated to. A profile with its own gateway runs it once that gateway
restarts, and until then may fail or mix versions, so restart it after an
update. As the profile's folder is a link, `hermes -p <name> plugins remove
conduit_push` removes only the link, and `plugins update` updates the main
install. A copy a profile had of its own (`hermes profile
create --clone` copies the plugins folder) is moved to the profile's
`plugins-backup/` folder, never deleted, unless it's newer than the main
install, which leaves the profile alone. Where the host can't make a link,
the main install is copied in instead and replaced at the next update.

### A host that manages the plugin (plugin 0.146.0+)

When something other than Conduit installs and upgrades the plugin (an image
that bakes a pinned version, a configuration manager), set
`CONDUIT_PUSH_MANAGED` in the dashboard's environment: `1` (or `true`, `yes`, `on`)
for a plain "managed", or a short text naming who manages it, such as
`CONDUIT_PUSH_MANAGED="Family farm"`. The capabilities route then reports
`"managed": true` (and `"managed_by"` for a text), Conduit asks nobody to
update the plugin on that host and says who keeps it up to date, and
`POST /self/update` pulls nothing: it answers 409, or, when the copy the host
put on disk waits for its restart (plugin 0.147.2+), runs only the gateway's
and the dashboard's restarts, as an update would. `POST /self/restart` and
`POST /self/gateway-work/restart-now` also run only when the host's new copy
awaits restart (otherwise 409), and profile plugin linking/enabling
(`POST /profiles/plugin` and startup profile sweeps) are refused on a managed
host. Hermes' own managed mode (`HERMES_MANAGED` / `.managed`) is treated as
managed the same way as `CONDUIT_PUSH_MANAGED`.
Leave it unset (or `0`) for a plugin you update from Conduit.

### A host without direct internet access (plugin 0.172.0+)

On a network where only this plugin should reach the internet, set
`CONDUIT_PUSH_PROXY` in the gateway's and the dashboard's environment to an
HTTP proxy and restart them, such as `CONDUIT_PUSH_PROXY=http://proxy.internal:3128` (an
`https://` proxy and a `user:password@` in the URL work too). The plugin's
own HTTPS and WSS traffic then goes through it: the relay (notifications,
calls, Lock Screen progress, pairing), the Watch's relay socket, Apple Maps lookups, and the voice providers the host calls (Gemini,
Qwen, GPT-Live, Grok, an `https://` Local Live front model or `wss://`
speech server). The rest of Hermes doesn't use it, unlike a process-wide
`HTTPS_PROXY`, which the plugin also follows when this is unset.

Plain HTTP and WS never go through it (loopback, a LAN or Tailscale
pairing claim, a speech server on your LAN), and a host named in `NO_PROXY`
is reached directly. SOCKS proxies aren't supported; most proxy clients also
offer an HTTP port. A value that isn't an `http://` or `https://` proxy URL
is ignored with a warning in the log, and
`hermes conduit-push status` shows the proxy in use (without its password)
or why it was ignored. WSS through the proxy needs websockets 15 or newer
in Hermes' environment; when `CONDUIT_PUSH_PROXY` is set to a valid proxy URL
on an older `websockets` (or if `push_proxy.py` cannot be loaded), proxied
HTTPS/WSS connections fail closed rather than bypassing the proxy. Proposed by aminrpg (#746).

### Pinning the relays a host uses (plugin 0.199.2+)

A host whose egress allows only known relays can say so with
`CONDUIT_RELAY_ALLOWLIST` in the gateway's and the dashboard's environment:
relay origins separated by commas or spaces, such as
`CONDUIT_RELAY_ALLOWLIST=https://push.milim.dev`. Pairing from Conduit,
`hermes conduit-push pair` and every request that carries the relay
credential then go only to those origins (scheme, host and port), and a
relay the claim answers with that isn't on the list isn't saved. A
self-hosted relay paired over the LAN needs both its LAN address and its
HTTPS `PUBLIC_URL` on the list. A value with no valid origin allows none.
Unset, any relay works as before. Suggested by malaiwah (#156).

Pairing codes expire after ten minutes and can only be claimed once.

With plugin 0.24+ Conduit pairs the active dashboard's profile by itself: it
creates the code and hands it to `POST /api/plugins/conduit_push/pair?profile=`
over your signed-in dashboard connection (see [Pairing from Conduit](#pairing-from-conduit-plugin-024)).

## Manage the pairing

```bash
# Show status without printing the credential
hermes conduit-push status

# Send a local test event through the relay
hermes conduit-push test

# Redact chat text from pushes (see Privacy and security)
hermes conduit-push redact on

# Revoke this profile's credentials, on every device it notifies
hermes conduit-push unpair
```

Update the plugin and restart Hermes:

```bash
hermes plugins update conduit_push
hermes gateway restart
```

The dashboard imports the plugin's routes once, so restart the dashboard as
well (or let Conduit do it: Settings > Conduit plugin > Update runs Hermes' own
plugin update, the gateway restart and [the dashboard restart](#updating-from-conduit-plugin-024)).

### On the Hermes dashboard (plugin 0.74+)

The dashboard's Sessions page shows a Conduit card at the top, once Conduit
has used this host. Hermes' own Connected Platforms card lists only the
gateway's messaging adapters (Matrix, the API server), and Conduit talks to
the dashboard instead, so it gets its own card:

- **App**: Connected while a Conduit gateway socket that opened a chat is
  open, or within 5 minutes of Conduit's last request to this plugin; Idle
  after that, with when it was last seen.
- **Push notifications**: Delivering (with the last push's time), Failing
  (with a short reason: the relay unreachable, its answer, a certificate),
  Refused or Blocked (the same marks `status` reports), Paired with nothing
  sent yet, or Not paired.
- **Conduit on iPhone** and **Conduit for desktop** (plugin 0.207+): whether
  each app has reached this host, on any profile, with a link to get the one
  that hasn't. Listed once an app that names itself (`X-Conduit-Platform:
  ios` or `desktop`, beside `X-Conduit-Client`) has connected, since older
  builds don't say which they are. Each app reads the same record to point
  you to the other once, only when the other has never reached this host.

It reads `GET /api/plugins/conduit_push/link-status` every 30 seconds. The
times live in `conduit-link-status.json` in the profile's Hermes home, written
at most once a minute each; which apps reached the host is kept in the root
Hermes home's copy. It holds no credential, relay address or device name.

## Events

The plugin currently emits notifications for:

- approval needed
- clarification or other input needed
- response ready, once the turn has ended: a turn that failed sends only its failure notice, not Hermes' error text as a reply (plugin 0.35+)
- failed turns
- completed background tasks: a delegated task that ends while the turn that started it is still running is part of that turn's reply and sends nothing of its own (plugin 0.35+)
- notification clears: a content-free signal that a chat's completion notification, or a waiting notification, was read or answered on another device (relay 0.35+, capability `notifications-clear`; see [Cleared on every device](#cleared-on-every-device-relay-035))
- calendar and reminder changes Hermes asks your phone to make (see [Calendar, Reminders, Focus and phone status](#calendar-reminders-focus-and-phone-status-from-conduit-plugin-027)): a notification to approve, or a silent wake for adds you let Hermes make without asking
- call requests: a job you asked to be called about has ended, Hermes asked to call you, or (alert calls) Hermes has waited a minute on your approval or answer, or a turn failed (see [Hermes calls you](#hermes-calls-you-plugin-013))
- group rooms: your agents' turns in a room another Hermes hosts send no reply or failure notification, since the room shows them. In a room this Hermes hosts, a turn's reply, failure, finished background task and approval open the room, titled with its name, not the bot's hidden chat there (plugin 0.150.1+), and a lead's pick of who answers sends nothing. A room where a lead picks who answers can push only the lead's replies (Group Settings in Conduit): the other members' replies stay in the room, while their approvals, questions and failed turns still push.

A turn in a session Hermes doesn't list as a conversation sends no reply, failure or background-task notification and shows no Lock Screen progress (plugin 0.153.7+): a script's `hermes chat --source tool`, a one-shot `hermes chat -q` or `-z`, and a Kanban worker. Their answers go to whoever ran them, and Conduit's chat lists hide those sessions. An approval or question from one still notifies, and so do a call you asked for and a notification the run wrote with `conduit_notify`.

A fork of a chat never notifies as the chat (plugin 0.119.1+): a step summary's `/btw` and the self-improvement review each answer from a fork that runs under the chat's session id, and on a Hermes that runs plugin hooks for forks (0.21 among them) the plugin keeps the fork's answer from going out as a reply and off the chat's Live Activity. An exact `[Silent]` assistant response does not emit a completion notification. Reply and task bodies are sent as plain text: Markdown fences, emphasis, headings, link targets and table rules are dropped (plugin 0.35+). No notification shows a file's path on the host (plugin 0.71.2+): a `MEDIA:` tag in a reply, a question, an approval, a call or a phone change, and in the answer card or call screen that comes with it, reads as 📎 and the file's name, or its type (`📎 PPTX`) when the name is only a hash, and `[[audio_as_voice]]` and `[[as_document]]` are dropped. A page the reply writes in HTML (a line starting with `<div>`, `<table>`, `<svg>` and the like, which Conduit draws in a page card) reads as `🗂 Page`, and the reply's other tags are dropped. A Hermes Desktop directive reads the same way (plugin 0.120.4+): a page shown with `::preview{file="…"}` as its file, and a Desktop plugin's card, such as hermes-rich-ui's `::richui{id="…"}`, as `🗂 hermes-rich-ui card`. Code in a reply's fenced block stays as written.

### Cron runs (plugin 0.33+)

A cron run notifies like any other turn, with two exceptions:

- A run whose reply is Hermes' cron silence marker doesn't notify, by the same rule Hermes uses to skip delivering it: `[SILENT]` (or `SILENT` / `NO_REPLY`) as the whole reply, on its own first or last line, or opening the reply (`[SILENT] No changes since yesterday`). A marker mid-sentence is real content and still notifies.
- You can turn a job's notifications off in Conduit's Cron tab. Its runs then send no reply or failure notification (and no automatic alert call; a call you asked for on the job still rings). The muted job ids live in the profile's `conduit-cron.json`; `GET /api/plugins/conduit_push/cron/notifications` lists them (`{"ok": true, "muted": [...], "act": [...], "shows_reports": true}`) and `PUT` with `{"job_id": "...", "notify": false}` changes one. Capability `cron-notifications`.

The plugin tells a cron run by its task id (`cron:<job id>:…`) or its classic session id (`cron_<job id>_<date>_<time>`).

Each run's own turn records what became of its notification, kept 30 days (the newest 500 runs) in the profile's `conduit-cron-push.json`, with no message text, credentials or device names. `GET /api/plugins/conduit_push/cron/push-outcomes?job_id=<id>` lists them newest first (capability `cron-push-outcomes`; leave out `job_id` for every job's), and Conduit shows them in the job's Run history. Each row names its run by `execution_id` (the run record's `cron_execution_id`, the `<execution>` in its task id) and `session_id`, and says:

- `outcome`: `delivered` (the relay handed it to Apple for at least one paired device, which doesn't mean it was seen), `muted` (held back on purpose), `failed` (a technical failure on every device), `uncertain` (it may have arrived), or `pending` while a device's retries run. `final` is true once every device's retries have ended. Across devices, delivered wins, then pending, uncertain, muted, and failed last, so `failed` means no device got it or may have.
- `reason`: one word, or null. Muted: `job_muted`, `nothing_to_report` (the silence marker), `chat_muted`, `on_screen`, `source_off`, `device_preferences`, `warnings_off`, `held_back` (another of the plugin's rules held it). Failed: `unreachable`, `relay_refused:<status>[:<word>]`, `relay_forgot_host`, `blocked_before_relay`, `clock_ahead`, `certificate`, `paused_after_refusal`, `unpaired`, `paired_again`, `relay_not_ready`, `no_chat_to_open`, `plugin_stopped` (the plugin was unloaded first), `queue_full`, `error` (anything else). Uncertain: `timed_out` (an attempt timed out after the request went out, even if a later one was refused), `host_stopped` (the process ended before its retries did), `call` (a call rang in its place), `unfinished` (the push was built but never reached a device's queue), `bot_chat` / `bot_chat_turn` (a run delivered to a Bot Chat: the note's push replaces this once it goes; when the bot acts on the report, its own reply is the notification, which the plugin can't tie to the run).
- `devices`: how many devices came to each outcome.

The newest push of a run is its outcome: a run whose turn failed after its reply was written reports its failure notice's push.

### Cron jobs delivered to a Bot Chat

Hermes delivers a job set to `deliver: bot-chat` (or `bot-chat:<profile>`) as a turn: the bot reads the report, acts on what needs action and summarizes it, a model call every run. With the plugin, such a job **just shows its report** in that bot's Bot Chat instead: it's written into the chat as a note, the way Hermes writes a cron result into a local chat, with no turn and no model call, and the bot sees it as context on its next turn. Pick **Let the bot act on it** for a job in Conduit's job editor to keep Hermes' turn for it. The choice is kept in the job's profile's `conduit-cron.json` beside the muted jobs: `GET /api/plugins/conduit_push/cron/notifications` lists the jobs that let the bot act under `act`, and `PUT` with `{"job_id": "...", "act": true}` changes one. Capability `cron-bot-chat-reports`; the route's `shows_reports` says whether this Hermes can write the note (Hermes v0.22.5 can't, its canary from late October can), and without it every job keeps Hermes' turn and Conduit offers no choice. A report shows only in a Bot Chat that exists. A run delivered to this profile's Bot Chat notifies once (plugin 0.195.5+): the note's push, titled `Cron job "<name>"`, opens the Bot Chat and takes the place of the run chat's reply or failure push (for a job the bot acts on, the Bot Chat's own reply is the notification). Only the run's own turn stands down: a question you ask in the run's chat afterwards notifies like any reply. A report that couldn't be written into the Bot Chat (none yet, or its owner kept refusing for a minute) still notifies, with a push that opens the run's own chat, or the Bot Chat when the run ended in another process than the one delivering it; with neither chat to open, nothing is sent. A picture or file the report delivers on a line of its own (`MEDIA:/path`) is written as `@image:/path` or `@file:/path`, which Hermes Desktop and Conduit show in a note as the picture or the file; a tag inside a sentence or in a code block stays as written.

## Privacy and security

- Pairing creates a revocable, profile-scoped credential.
- The credential is stored in the profile-aware Hermes home as `conduit-push.json` with mode `0600` on supported systems.
- Authorization credentials are never written to logs or printed by `status`.
- Hook callbacks enqueue bounded events; HTTPS delivery runs on a background worker and does not block the agent loop. Two waits are bounded instead (plugin 0.81.2+), for a process that exits right after its turn, such as a restart-safe cron job's worker: a turn end that sends a call request waits up to 3 seconds for it to reach the relay, and the process's exit waits up to 3 seconds for queued notifications and up to 10 for call requests still retrying (call requests first, so a fallback push they queue is among those notifications).
- A delivery that fails on the way (no connection, a timeout, `408`, `429` or a `5xx` from the relay) is sent again with the same event ID after 1, 2 and 4 seconds, for at most about 30 seconds per event; the relay drops the repeats it already accepted. One thread delivers the queue (up to 256 events, one per device a profile notifies), approvals and questions ahead of everything else, so they don't wait behind retries of finished-turn notices (plugin 0.177.15+). A queued event goes out only under the pairing that accepted it: pairing again drops what was queued before, and a key rotation doesn't. A sealed push the relay refuses as `e2e_clock_ahead` (this host's clock more than an hour ahead of the relay's) is sealed again once by the relay's clock, which that refusal's `Date` gives it. Other refusals are not retried. A `401` means the relay no longer knows this gateway (Conduit removed it, or the relay lost its data): the pairing is kept, and `status` says to pair again from Conduit until a delivery is accepted again. A `401` or `403` also parks notifications for that pairing (plugin 0.55.1+): events are dropped for 1 minute, doubling with each refusal in a row up to 30 minutes, then the next event goes out as the probe and an accepted one (or an accepted `test`) ends the pause; a clarify question asked meanwhile uses the native prompt at once (Live Activity reports pause 30 minutes on their own). A `403` with no JSON body comes from something in front of the relay (a firewall or rate limiter) blocking this host's address: `status` says so instead of telling you to pair again, since a pairing claim meets the same block, and Conduit's pairing status reports it as `relay_blocked`.
- Disabling or reloading the plugin (on a Hermes with plugin unload callbacks) stops its background work: notifications still queued and replies waiting for their turn's end are dropped, the delivery and Lock Screen threads end, and a call held until your call ends is kept for the next load instead of going out.
- The health, location, maps, calendar, phone, contacts and calls tools refuse delegated subagents, including one whose session id a compaction replaced (`compression.in_place: false`): the plugin asks Hermes' delegation flag (Hermes 0.22+) and follows the compaction links in Hermes' session store back to the subagent it was (plugin 0.51.6+).
- Event titles and bodies are length-limited before delivery.
- Lock Screen previews are disabled by default in Hermes Conduit.
- **End-to-end encryption** (plugin 0.5+, relay 0.5+, a Conduit build with encrypted notifications): Conduit creates a secret for each pairing on the phone and hands it to this profile over your Hermes dashboard connection, so it never passes through the relay. From then on every notification's title, body, profile (and the bot's name), session and decision card is sealed with it (ChaCha20-Poly1305, keys derived with HKDF-SHA256), the phone decrypts it in a Notification Service Extension, and clarify answers come back sealed for this profile. The relay and APNs see only routing data: the event type, opaque ids, a keyed thread token and timing. Each sealed notification carries when it was sealed, and the phone opens one for a day; dated more than an hour ahead of the phone, it shows only generic text. A host whose clock runs ahead of the relay's seals by the relay's clock instead (plugin 0.127.5+, relay 0.26.1+), which the relay's answers give it, and logs how far off it is; set the host's time (NTP) to fix it. A pairing that has a key never sends plaintext content again, and only accepts clarify answers sealed by the phone: an answer it refuses ends the question at once, and Hermes is told the refused answer didn't count, so it can ask again; a form's other answers that the phone did seal still stand (plugin 0.177.32+). `hermes conduit-push status` shows whether it's on; Conduit turns it on by itself when it connects to this host. Run `hermes conduit-push test --corrupt` to check that the phone shows only generic text for a push it can't verify. The secret is only as private in transit as your dashboard connection (HTTPS or a private tunnel is recommended). Keys rotate (plugin 0.71+ and a Conduit build that rotates): Conduit hands over a new secret when the key is 30 days old (7 days with plugin 0.72+), when you tap Rotate in Conduit's Settings > Notifications, or after `hermes conduit-push e2e rotate` on this host, the next time it connects to the dashboard. Pushes are sealed with the new key at once; the old one still opens clarify answers for 7 days, so nothing in flight is lost. For a key that may have leaked, `hermes conduit-push e2e rotate --now` skips that overlap; the current key still seals notifications until Conduit next connects, so `hermes conduit-push unpair` is the way to cut it off at once. A key copied from a backup then stops opening new notifications, though it can still open ones captured while it was in use. From plugin 0.72 Conduit rotates inline instead, every 7 days (`POST /e2e/rotate`): its request, sealed with the current key, carries a fresh X25519 share and, on iOS 26 and later, an ML-KEM-768 encapsulation key; this profile answers with its share and the ML-KEM ciphertext, and both derive the new secret from the exchange mixed with the old secret (HKDF-SHA256). The new secret never crosses the dashboard connection, so only a pairing's first key depends on it, and with ML-KEM even a recording of that first handover can't open notifications after the first rotation. `hermes conduit-push status` says which kind of key is in use. ML-KEM needs `cryptography` with ML-KEM support (version 47 or later, built against OpenSSL 3.5); without it the profile offers X25519 only. To make the first handover quantum-safe too, let your HTTPS front end offer the hybrid TLS group X25519MLKEM768 (nginx 1.25+ with OpenSSL 3.5+: `ssl_ecdh_curve X25519MLKEM768:X25519:secp256r1:secp384r1;`); iOS 26 uses it automatically.
- `hermes conduit-push redact on` keeps chat content from leaving the gateway: events carry no title or body text, approval cards say "Hermes needs your approval. Open Conduit for details." and carry no command (so their notifications offer no Approve), and clarify cards replace question text with generic copy and omit clarify choice labels so chat text never transits the relay. The routing fields needed to recover the card stay (session key or request id, question ids, and for approvals the fixed `once`/`session`/`always`/`deny` vocabulary), and opening Conduit shows the full unredacted card locally. `status` shows the current setting; `redact off` restores full content, including for events still waiting in the local delivery queue.

- Besides notifications, the relay carries call pushes (sealed like notifications, except the "stopped ringing" notice), Lock Screen progress (phase, a tool category from a fixed list, tool count and context percentage, never chat text; `redact on` drops the category), Apple Watch grants and audio (sealed per call), the one-time codes that prove a phone holds its APNs token, and short-lived Apple Maps tokens for the host maps engine (the relay never sees the lookups). Health, location, calendar, phone and contacts data never pass through it.

The public relay URL is part of the client protocol. APNs signing material (the `.p8` key) is never committed — see the relay directory below for how to deploy your own.

## Push relay

The push relay is the server component that receives events from Hermes gateways and delivers them to iOS devices via APNs. The source lives in [`relay/`](relay/).

**Architecture:** Hermes plugin → HTTPS → relay → APNs → Conduit app

The relay handles device registration, pairing codes, per-installation preferences, rate limiting, and idempotent event delivery. It uses only the Node.js standard library (no npm dependencies).

### Self-hosting

**A self-hosted relay only works with a Conduit build you sign yourself.** APNs only accepts notifications for the App Store app (`com.milim.relay`) when they are signed with a key from its developer team, so a relay running anyone else's key can't reach the App Store build, even if you enter its address under Settings > Notifications > Push relay. To self-host end to end you need your own Apple Developer account, a build of [Hermes Conduit](https://github.com/kaishi00/hermes-conduit) under your own bundle id, and an APNs key for that bundle id in the relay below (`APNS_TOPIC` must be your bundle id). If you only want the relay operator to stop seeing your content, you don't need to self-host: with end-to-end encryption on (see Privacy and security) the shared relay only sees routing data.

```shell
cd relay/deploy

# 1. Copy and fill in environment
cp .env.example .env
# Edit .env with your PUBLIC_URL and Apple developer credentials

# 2. Place your APNs signing key
mkdir -p secrets
cp /path/to/AuthKey_XXXXXX.p8 secrets/apns-production.p8

# 3. Create the data directory, owned by the image's node user (uid 1000)
mkdir -p data
sudo chown 1000:1000 data

# 4. Build and run
docker compose up -d
```

Skip step 3 and Docker creates `data/` owned by root on a Linux host. The relay runs as `node`, can't write there, and exits at startup naming the directory. Docker Desktop on macOS maps ownership through its file sharing, which hides this.

The relay listens on port 9120. Put it behind an HTTPS reverse proxy (the relay validates that `PUBLIC_URL` uses HTTPS). If the proxy sends `X-Forwarded-For`, set `TRUST_PROXY` to the number of proxies in front of the relay (`1` for one): the relay rate-limits by the address the outermost trusted proxy appended, never by an entry the client sent itself. That holds only when every request comes through the proxy, so don't publish port 9120 or share its network with anything else. `APNS_MODE`, `APNS_CAPTURE_PATH` and `APNS_VOIP_FAILURE` are test settings; a relay refuses to start with them.

The plugin sends relay credentials only over HTTPS with a trusted certificate (plain HTTP only to the same machine), and never follows a redirect. You can pair over plain HTTP against a LAN or Tailscale address, for example `hermes conduit-push pair XXXXX-XXXXX --relay-url http://100.x.y.z:9120`: the relay answers with its HTTPS `PUBLIC_URL`, and the plugin saves and uses that from then on. Pair that way only on a network you trust: whatever answers on that address chooses the HTTPS relay this host uses from then on.

**What stays secret:**

| File | Contents | Gitignored |
|------|----------|------------|
| `.env` | APNs key ID, team ID, topic, public URL | Yes |
| `secrets/*.p8` | Apple Push Notification signing key | Yes |
| `data/relay.json` | Installation records, gateway credentials | Yes |
| `data/crash-reports/` | Crash and freeze reports testers sent | Yes |

See [`relay/deploy/.env.example`](relay/deploy/.env.example) for all required environment variables.

Check retained installation capacity without changing the data file. From the
repository root, pass the mounted JSON path directly:

```shell
node relay/src/storage-status.mjs relay/deploy/data/relay.json
```

Or, from `relay/deploy`, inspect the running Compose service:

```shell
docker compose exec conduit-push npm run --silent storage:status
```

The command prints only total, active, inactive, and maximum installation
counts. Inactive installations remain in the store and still consume slots:
automatic APNs deactivation and repeated uninstall/reinstall cycles count
toward the installation limit (50,000 by default, `RELAY_MAX_INSTALLATIONS`),
which the printed maximum reflects. Review counts before scheduling offline data
maintenance. `DELETE /v1/installations/:id` deactivates an installation and
does not free its slot right away. When the relay is full, a new
registration takes the slot of the longest-inactive installation (with its
pairing codes and parked decisions): an inactive installation can never be
used again, since its credential no longer authenticates and its hosts'
events are refused. Only a relay full of active installations refuses new
ones.

### Crash and freeze reports

After Conduit crashes or freezes, iOS hands it a MetricKit diagnostic on the
next launch, and Conduit asks the user once whether to send it. Send posts
the diagnostic (call stacks, exception and termination codes, version, build,
iOS version and device model; never an exception's message text) to
`POST /v1/crash-reports` on the developer's relay (`push.milim.dev`), even
when the user's notifications use another relay. A report can also carry a
chat trace (relay 0.25+): the lines Conduit's chat screen recorded just
before (sizes, offsets, row counts and what moved the chat; never message
text), at most 2,000 lines of at most 160 characters, each only letters,
digits, spaces and `()._,:;+=<>/#%[]-`. A user who sees a chat jump or stop
responding sends the trace on its own from Settings > Connection >
Diagnostics & logs (kind `chat`), and the trace says what saved it: `jump`,
`stall`, `storm`, `rebuild`, `blank` (rows on screen that no cell drew, relay 0.27+) or
`manual`. The relay answers a post whose trace it kept with `"trace": true`, so the app deletes its copy only then. A post holds at most 1,000,000
characters, and the relay keeps only the diagnostic keys it names
(metadata codes, exception type and name, stack frames, 512 levels of a
stack), at most 600,000 bytes of them, with the trace, so the folder stays under about 1 GB. The relay keeps each as a file under
`data/crash-reports/`, at most 1,000 and for 90 days, and takes at most 10
an hour from one address and 500 a day in all. The route takes posts from
anyone, so a flood from many addresses can spend the day's 500 or push the
oldest reports past the 1,000; the stacks are what matter, and a crash that
keeps happening comes back. It takes reports only when
`CRASH_REPORTS_TOKEN` (32 characters or more; a shorter one leaves reports
off) is set in `.env`; the same token reads them, in place of `<token>`:

```shell
curl -H "Authorization: Bearer <token>" "$PUBLIC_URL/v1/crash-reports?build=236"
curl -H "Authorization: Bearer <token>" "$PUBLIC_URL/v1/crash-reports/<id>"
```

The list gives each report's id, build, device, kind and `signature`, a hash
of its exception codes and top frames, so reports of one fault group. The
stacks are unsymbolicated MetricKit frames (binary name and offset); match
them to the build's dSYM with `atos`.

For offline reclamation, `storage:prune-inactive` previews the number of
eligible records by default. It removes only installations that have been
inactive and unchanged for at least 30 days, have no gateway credentials,
and have no pairing or pending-decision references. Active, recent, legacy
gateway-bound, and referenced records are preserved; other store sections
are left unchanged. Malformed state causes a generic failure without writes.

From `relay/deploy`, stop every relay writer before previewing or applying:

```shell
docker compose stop conduit-push
docker compose run --rm --no-deps conduit-push npm run --silent storage:prune-inactive
```

Review the counts, then explicitly apply and restart:

```shell
docker compose run --rm --no-deps conduit-push npm run --silent storage:prune-inactive -- --apply --relay-stopped
docker compose start conduit-push
```

The command creates an exclusive, exact-byte `relay.json.backup-*` beside
the data file before atomically replacing it. Backups contain credentials
and private messages: protect them like the original data file. The
`--relay-stopped` flag acknowledges the offline requirement; it does not
stop running writers. A byte comparison detects changes before replacement,
but cannot make concurrent maintenance safe. Preview and zero-eligible runs
create no backup and change no files. For a direct Node invocation, use
`node relay/src/storage-prune-inactive.mjs PATH_TO_RELAY_JSON` and the same
explicit flags when applying. Reclamation is operator-run, never automatic;
gateway-bound inactive records still require separately reviewed maintenance.

### Relay API

| Method | Path | Purpose |
|--------|------|---------|
| GET, HEAD | `/` | Says the relay is up (its version and where the health check is), for a person checking it in a browser |
| GET, HEAD | `/healthz` | Health check |
| GET | `/v1/meta` | The relay's version and capabilities, and with a phone's credential each paired gateway's plugin version and capabilities; a gateway's credential reads only the first two (0.21+), which the plugin checks before sending an event an older relay refuses |
| POST | `/v1/token-challenges` | Push a one-time registration nonce to `device_token` (`bundle_id`, `environment` as for registering); 0.16+ |
| POST | `/v1/installations` | Register a device; `token_proof` carries the pushed nonce (see "Registration proof") |
| PUT | `/v1/installations/:id` | Update device token (a new one needs `token_proof`), PushKit token (`voip_token`, `null` clears it), the paired Apple Watch's PushKit token (`watch_voip_token`, 0.10+), location push token (`location_token`, 0.12+) / preferences |
| DELETE | `/v1/installations/:id` | Deactivate a device |
| DELETE | `/v1/installations/:id/gateways/:gateway_id` | The device drops one of its pairings; Conduit does when a dashboard is removed, so its host is refused (401) whether or not it can be reached; 204 also for one already gone (0.28+, capability `device-gateway-removal`) |
| POST | `/v1/installations/:id/pairings` | Create a pairing code |
| POST | `/v1/pairings/claim` | Claim a pairing code (gateway side) |
| POST | `/v1/events` | Deliver a notification event; a reply's `level` (`passive`, `active` or `time-sensitive`) sets its interruption level (0.20+, capability `push-levels`); `notifications.clear` is a content-free background clear with a 3 s coalesce per installation, 120/hour rate limit and 400 `invalid_clear` (0.35+, capability `notifications-clear`) |
| DELETE | `/v1/gateways/current` | Revoke a gateway credential; `?replaced_by=<installation id>` names the phone a re-pair moved it to, so the Apple Watch's ring follows (0.23+) |
| PUT / DELETE | `/v1/installations/:id/live-activities` | Register (`push_token`, `session_ids`) or remove (`push_token`) the Live Activity the phone started for a chat (0.15+) |
| PUT / DELETE | `/v1/installations/:id/live-activities/start-token` | Keep (`push_token`, optional `language`) or remove the phone's ActivityKit push-to-start token, for cards of turns sent from another device (0.30+) |
| POST | `/v1/live-activity` | Report a running turn's progress (`session_id`, `state`, optional `end`, optional `start` with `sealed` and `started_ago` for a turn sent from another device, 0.30+); answers `tracked` (gateway side, 0.15+) |
| POST | `/v1/watch-tools/grants` | Open a Watch tool grant for one call (gateway side) |
| GET | `/v1/watch-tools/grants/:id/calls` | Long-poll for the grant's Watch tool calls (gateway side) |
| POST | `/v1/watch-tools/grants/:id/results/:rid` | Answer one Watch tool call (gateway side) |
| POST | `/v1/watch-tools/grants/:id/calls` | A Watch tool call, held open until the gateway answers (Watch side, the grant's relay key) |
| DELETE | `/v1/watch-tools/grants/:id` | Close a grant (either side; always 204, so a wrong key learns nothing) |
| GET (WebSocket) | `/v1/watch-audio/:id/host` | The gateway's side of a Watch call's audio (a grant opened with `audio: true`) |
| GET (WebSocket) | `/v1/watch-audio/:id/watch` | The Watch's side of it (the grant's relay key) |
| POST | `/v1/rings/:id/settled` | The phone or the Watch answered or declined a call that rings on both (0.10+; the ring's token from the call push). A computer may also settle `by: "computer"` with outcome `answered` or `declined` (0.35+; `declined` stops the phone/Watch without counting as answered; a computer's settle of either outcome between 45 s and its 60 s limit stops only the Watch (relay 0.35.1+)); the first settle wins, later ones answer 409 `already_settled` |
| GET | `/v1/rings/:id/settled` | How the ring settled, for a device whose stop push didn't land: 204 while it rings, else `{id, by, settled}` and the Watch's sealed `start` when it answered (0.34+; the ring's token as the bearer, `no-store`) |
| PUT | `/v1/rings/:id/session` | The phone stores the sealed session of a call the Watch answered (0.11+; the ring's token) |
| GET | `/v1/rings/:id/session` | The Watch fetches it, waiting up to `?wait=20` seconds (0.11+; the ring's token as the bearer) |
| POST | `/v1/rings/:id/control` | The phone or the Watch mutes, unmutes or ends a call the Watch answered that stays on the phone's headset (0.17+; the ring's token) |
| GET | `/v1/rings/:id/control` | Either reads the other's change past `?after=` its last seq, waiting up to `?wait=20` seconds (0.17+; the ring's token as the bearer) |
| POST | `/v1/crash-reports` | A crash or freeze report from Conduit, or a chat trace on its own (0.25+), no credential (0.24+, capability `crash-reports`; see "Crash and freeze reports") |
| GET | `/v1/crash-reports`, `/v1/crash-reports/:id` | List reports (`?build=`) or read one (`CRASH_REPORTS_TOKEN` as the bearer) |

Watch tool grants carry an Apple Watch call's lookups while the Watch can't
reach Conduit on the iPhone. Calls and answers are sealed with a per-call key
the relay never sees (ChaCha20-Poly1305, bound to the grant, call id and
direction), so the relay only forwards ciphertext. Grants live in memory,
last at most 30 minutes and 120 calls, and a restart drops them; the Watch
then falls back to the iPhone. Revoking a gateway, or deactivating its
installation, closes its grants at once, with their waiting calls, host polls
and audio bridges. A relay holding its maximum of grants answers a
new one with 503 `watch_grant_capacity`, and that call's lookups go through
the iPhone.

A grant opened with `audio: true` (relay 0.7+) can also carry the call's live
audio for GPT-Live and Grok on the Watch: the gateway and the Watch each open
a WebSocket, and the relay copies binary messages between them. They are
sealed end to end like the tool calls; the relay reads only a message's first
byte, which is never 0 (its own two-byte notices to the gateway: Watch
connected, Watch gone). Limits per socket: 64 KB a message, 96 KB/s averaged
over 5 s, 60 s of silence; bridges are capped per gateway and per relay (see
below).

A call rings on the Apple Watch too (relay 0.10+) when the phone registered the
Watch's own PushKit token: iOS doesn't pass a calling app's call to the Watch,
so the relay sends the call push to both, with topic `APNS_WATCH_TOPIC`
(default `<APNS_TOPIC>.watchkitapp`, then `.voip`). Both pushes carry the same
`ring`: an id, a token that only those pushes hold, and the `url` to settle it
at, since the Watch knows no relay address of its own. The device that answers
or declines posts `{token, by: "phone"|"watch", outcome: "answered"|"declined"}`
to `/v1/rings/:id/settled`, and the relay sends the other device a VoIP push
`{conduit: {ring: {id, settled, by}}}` that expires after a minute, so it stops
ringing. The first settle wins; a later one gets 409 with how the ring was
settled, and an unknown ring or wrong token gets 404. Rings live in memory for
10 minutes, and a restart drops them: the other device then rings out. A Watch
token APNs refuses as gone is forgotten, and the phone still rings. A Watch
push refused with `DeviceTokenNotForTopic` keeps the token and logs
`check APNS_WATCH_TOPIC`: the setting is wrong, not the token. The `.p8` key
must be allowed to push to the Watch app's bundle id as well as the iPhone
app's: a team-scoped key is, but a topic-specific key that lists only the
iPhone app gets `TopicDisallowed` for every Watch push. The relay then keeps
the token and logs `apns key not allowed for this topic`. A Watch push that
APNs accepts logs `watch voip sent`.

A settle carries `outcome: "answered"` or `"declined"`; a computer may send
either (relay 0.35+). The first settle wins, and its outcome and `by` ride
in the other device's stop push (`ring.settled`), so a ring declined on the
computer stops the phone and Watch as declined, never as answered. A
computer's settle 45 s or more into the ring is kept but pushes the phone no
stop (relay 0.35.1+): it has rung out by then, and iOS closes Conduit over a
call push with no call to show, then holds back its calls. A later
settle answers 409 `already_settled` with how it settled.

A stop push that doesn't land isn't sent again. Instead, while a call rings,
the phone, the Watch and the plugin (for a computer listening for rings) read
`GET /v1/rings/:id/settled` every second or two, so a lost stop push still
stops them, and the phone still gets the Watch's sealed start; on a relay
before 0.34 the read answers 404 and the other device rings out on its own. The settle answer's `notified` says only that the other device has a
PushKit token at the relay, so a stop push went to it, not that it arrived.

A call answered on the Watch starts through the relay too (0.11+): the Watch's
link to the iPhone stays down under the system call screen, so it can't ask
Conduit there for the call's session. Its settle carries a sealed `start`,
which the relay forwards untouched in the phone's stop push (`ring.start`).
Conduit builds the session as for any Watch call and stores it, sealed, with
`PUT /v1/rings/:id/session {token, sealed}`; the Watch fetches it with
`GET /v1/rings/:id/session?wait=20` and the ring's token as the bearer (200
with `sealed`, or 204 when nothing came in time). Both are sealed with a key
only the phone and the Watch hold, so the relay sees their size and nothing
else. A session can be stored only for a ring the Watch answered (409
otherwise), lasts 2 minutes in memory, and is at most 96 KB; the relay holds
32 MB of them at most, dropping the oldest first, and a ring takes two waiting
fetches at a time. An older relay ignores `start`, and the Watch then starts
the call over its link to the iPhone, as before.

A call the Watch answers while the phone has a headset on (AirPods) stays on
the phone, so its voice plays there as a phone call's does, and the Watch's
call screen keeps Mute and End. The phone answers its own ring, says so in the
session it stores (`callOnPhone`), and the two share the call's mute and end
through `/v1/rings/:id/control`: either posts `{token, by, muted?, ended?}`,
and each long-polls `GET ?after=<seq>&wait=20` for the other's (200 with
`{seq, muted, ended, by}`, or 204 when nothing changed in time). Only those
flags go through. A control exists only for a ring the Watch answered (409
otherwise); a call once ended stays ended, and a ring takes four waiting reads
at a time. Each read or write keeps the ring another 10 minutes, up to 4 hours
after it rang. A restart drops rings, so a write with `adopt: true` brings an
unknown ring back as a control alone, with the token of the first write: the
id is what an adoption trusts. Only the call's two devices know a ring's id,
which the relay's logs leave out. Each device
whose read comes back 404 writes its state again with it and reads on from
`after=0` (an adopted ring counts from 1 again), and a
change made while the relay was down is retried. Adopted rings are capped at
1,000, apart from ringing calls, which they never push out. On a relay older
than 0.17 the control is 404, and the Watch takes the call as before.

### Registration proof

A phone proves it holds the APNs device token it registers. It asks
`POST /v1/token-challenges` for a challenge, the relay sends a silent push
carrying a one-time nonce (`conduit_token_challenge`) to that token, and the
phone sends the nonce back as `token_proof` with `POST /v1/installations`, or
with a `PUT` that moves the installation to a new device token. A nonce lasts
10 minutes and works once. Without a proof the relay answers `403`
`token_proof_required`; a wrong or expired one gets `token_proof_invalid`.

So a token that leaks (a data-file backup, a log) can't be bound to someone
else's installation, and filling the relay's installation slots takes real
phones running the app rather than a script. A proven registration retires
the same phone's earlier installations for that token. PushKit and location
tokens can't be challenged this way, so a registration or update naming one
that another active installation already holds is accepted without it: a
registration gets none (`voip`, `watch_voip` or `location` comes back
`false`), and an update keeps the token the installation had.

A Watch moves to a new iPhone with its PushKit token, which the old phone's
installation still holds (0.23+). The new installation's answer says
`watch_voip_elsewhere: true`, and the relay remembers the token it asked for.
When the host pairs a profile with the new phone, the plugin (0.113+) revokes
the old pairing with `?replaced_by=<new installation>`, and the Watch token
moves there if that installation asked for that very token. An old phone a
re-pair leaves with no pairing lets its Watch token go anyway (nothing can
ring it), and the phone that wants it takes it with its next update; an
unpair keeps it, so pairing the same phone again rings the Watch too.

A challenge answers `400 invalid_device_token` when APNs refuses the token,
so it shows whether a token is currently live for the app. The nonce never
reaches whoever asked, so that grants nothing else, and per-token, per-IP
and relay-wide limits bound such probing.

`RELAY_TOKEN_PROOF` is `required` by default. `optional` still accepts
registrations and token changes without a proof (a proof that is sent must
be valid): use it only while app builds from before token proof still need
to register. Installations registered before token proof keep working
either way; they need a proof only to move to a new device token.

### Capacity and admission limits

The defaults are sized for the shared public relay with thousands of
installations. Each bound is a backstop against floods, not a quota ordinary
traffic reaches. Every one can be changed with the environment variable next
to it: unset or empty keeps the default, and anything other than a positive
integer stops the relay at boot.

| Bound | Default | Variable |
|-------|---------|----------|
| Installations, inactive ones included | 50,000 | `RELAY_MAX_INSTALLATIONS` |
| Gateways per installation | 64 | `RELAY_MAX_GATEWAYS_PER_INSTALLATION` |
| Event IDs remembered per installation | 5,000 | `RELAY_MAX_EVENT_IDS_PER_INSTALLATION` |
| Event IDs remembered across the relay | 250,000 | `RELAY_MAX_EVENT_IDS` |
| Active clarify decisions across the relay | 1,024 | `RELAY_MAX_ACTIVE_DECISIONS` |
| Retained clarify decisions across the relay | 4,096 | `RELAY_MAX_RETAINED_DECISIONS` |
| Registrations per minute | 24 | `RELAY_REGISTRATIONS_PER_MINUTE` |
| Registration challenges per minute (each is a push; also 5 per device token per 10 minutes and 12 per IP address per minute, fixed) | 240 | `RELAY_TOKEN_CHALLENGES_PER_MINUTE` |
| Events per minute | 6,000 | `RELAY_EVENTS_PER_MINUTE` |
| Device updates that change state, pairing creations, and valid claims per minute | 240 | `RELAY_DEVICE_CHANGES_PER_MINUTE` |
| Decision answers and releases that change state per minute | 600 | `RELAY_DECISION_ACTIONS_PER_MINUTE` |
| Installation deactivations and gateway revocations per minute | 24 | `RELAY_REVOCATIONS_PER_MINUTE` |
| Live Watch tool grants across the relay | 2,048 | `RELAY_MAX_WATCH_GRANTS` |
| Live Watch tool grants per gateway (a new one closes the oldest) | 4 | `RELAY_MAX_WATCH_GRANTS_PER_GATEWAY` |
| Live Watch audio bridges across the relay (GPT-Live and Grok on the Watch) | 200 | `RELAY_MAX_WATCH_AUDIO_BRIDGES` |
| Live Watch audio bridges per gateway | 2 | `RELAY_MAX_WATCH_AUDIO_BRIDGES_PER_GATEWAY` |
| Watch tool calls per minute | 1,200 | `RELAY_WATCH_CALLS_PER_MINUTE` |
| Hermes call requests per installation per day (each new request counts, even one that rings no device; one iPhone's profiles share it, each also held to its own limit of at most 60) | 240 | `RELAY_CALLS_PER_INSTALLATION_PER_DAY` |
| Live Activities held in memory, relay-wide / per phone (the oldest is forgotten past either) | 50,000 / 8 | `RELAY_MAX_LIVE_ACTIVITIES` / `RELAY_MAX_LIVE_ACTIVITIES_PER_INSTALLATION` |
| Live Activity registrations per minute, relay-wide | 3,000 | `RELAY_LIVE_ACTIVITY_REGISTRATIONS_PER_MINUTE` |
| Live Activity reports for a watched turn per minute, relay-wide | 30,000 | `RELAY_LIVE_ACTIVITY_UPDATES_PER_MINUTE` |
| Live Activity registrations and removals per phone / per IP address, per minute (fixed) | 60 / 120 | |

Event IDs only prevent a repeated delivery of the same event within 24 hours,
so the relay keeps them in memory and never writes them to the data file. A
restart forgets them, which costs at most one duplicate push; replaying an
event after a restart needs that gateway's credential, which can send new
events anyway. An event whose push fails in a way a retry can fix (APNs
refused or unreachable, an hourly limit) gives its ID back, so the plugin's
retry is sent; a push APNs took but whose answer was lost can therefore show
twice. A clarify decision is the exception: it keeps its ID, because a retry
can't re-park it, and the plugin falls back to Hermes' own clarify path. An
installation at its event-ID bound forgets its own oldest ID, and at the
relay-wide bound the installation holding the most IDs forgets its oldest, so
neither bound rejects an event. A gateway's last-seen time and plugin version
are written at most every five seconds, and on shutdown, instead of on every
event. Each of those writes is still a full rewrite of the data file, so a busy
relay spends one whole-file write per five seconds on them rather than two per
event.

Installations, gateways, and clarify decisions are persistent. A new record is
rejected with HTTP 429 when its bound is full; the relay never evicts existing
credentials. A store already above a limit when upgraded keeps every record,
but cannot add records of that kind until the operator raises the limit or
removes records while the relay is stopped. Re-pairing a profile adds a
gateway without revoking the previous one, which is why the gateway bound is
generous.

The per-minute budgets are process-wide and separate for each class of
action, so a flood of one kind cannot starve the others. Validation, capacity
rejection, and per-client limits run before a budget is charged. Unchanged
device updates, already-accepted events without plugin metadata, non-mutating
decision responses, and repeated cancellations use no budget and do not
rewrite the store; health checks and decision polling use none either. The
per-installation limits of 30 events and 30 device updates per minute still
apply.

Run exactly one relay process/replica per `DATA_PATH`. The relay caches its
state and rewrites the whole JSON file on every persistent change; atomic
replacement does not coordinate multiple writers, and sharing the file
between processes can lose updates. The budgets are per process. A hostile
flood can still saturate a budget or a bound, and installation IDs alone
cannot establish fairness between actors.

## Lock Screen progress (plugin 0.32+)

When you send a message from Conduit, it starts a Live Activity on the Lock
Screen and in the Dynamic Island: what Hermes is doing (thinking, running a
kind of tool, waiting for your approval or answer), how long the turn has run,
how many tools it used and how full its context is. Conduit updates it itself
while it is open; once you leave it, the plugin keeps it current through the
relay (relay 0.15+), and the end of the turn ends it.

- The phone registers the activity's push token with the relay under the
  chat's session ids. The plugin reports each turn it runs: phase changes,
  tool starts, approvals and clarify questions, and each model request's
  context use (`pre_api_request` / `post_api_request`, which older Hermes
  versions may not have; the rest still works without them).
- Reports are coalesced: at most one every 5 seconds per watched turn, the end
  at once. The relay answers whether the phone is watching; a turn nobody
  watches is asked about again only every 15 seconds, and a relay without the
  route turns reporting off for half an hour.
- Live Activity payloads are rendered by iOS itself, so they can't be sealed
  end to end like notifications. What reaches the relay and APNs is coarse on
  purpose: the session id, a phase, a tool category from a fixed list
  (`terminal`, `files`, `web`, `browser`, `connector`…, never a tool's name,
  arguments or output), a tool count and a context percentage. The chat's
  title stays on the phone, except on a card the relay starts for a turn sent
  from Conduit for desktop: there the title, the bot's name and its profile
  ride sealed with the pairing's end-to-end key, unreadable to the relay and
  APNs. With `redact on` the tool category and those details are left out
  too.
- One phone can pair with several hosts. The first host to report on an
  activity owns it (relay 0.28.1+); another host paired with the same phone
  is answered as if nobody watched and never reaches that card, even if it
  names the same session id (#156).
- With several cards on the Lock Screen, the newest turn's is on top: Conduit
  and the relay give each card its turn's start as its relevance score
  (relay 0.34.1+; iOS otherwise keeps the first card started on top).
- The relay keeps registrations in memory only (at most 8 hours, the longest
  iOS runs an activity). A relay restart stops updates; the activity then
  shows as out of date on the phone and Conduit ends it when you open it.
- A message sent from your computer (Conduit for desktop, or Conduit on a
  Mac) shows on the iPhone too (plugin 0.251+, relay 0.30+). Conduit says
  where it sent a message from (see Where in Conduit a message was sent), and for
  a turn sent from a computer the plugin's reports carry a `start` until the
  relay answers that a card is up: the relay starts it with the iPhone's
  ActivityKit push-to-start token, which Conduit for iPhone keeps on the
  relay while Lock Screen progress and its Messages from your computer
  switch are on. The chat's title, the bot's name and its profile ride in
  the card sealed end to end (the same keys as notifications), which only
  Conduit and its widget opens; with `redact on` they stay home and the card
  shows the bot's place without a title. iOS shows a started card with a
  silent alert, so the iPhone's screen lights up once per turn. The relay
  keeps the push-to-start token with the phone's registration.

## Batch clarify decisions (plugin 0.3+)

Current Hermes lets one `clarify` call ask several questions
(`questions: [{qid, question, choices, multi_select}]`). The plugin relays
the FULL batch to Conduit instead of collapsing it to the first question:

- The pushed decision carries `questions[]` with the gateway qids, choices,
  and `multi_select` flags. The old collapsed `question`/`choices` summary
  still rides along, so pre-0.3 Conduit builds keep rendering an answerable
  first-question card.
- The relay stores per-question answers with **first-answer-wins per qid**:
  two devices answering the same qid resolve to one lock (the loser gets a
  409), and the decision completes only when every qid is locked.
- Devices answer per question with
  `POST /v1/decisions/:id/respond {"question_id": "q…", "answer": "…"}`
  and receive the remaining open qids back (`POST /v1/decisions/:id` is
  kept as a backward-compatible alias running the same handler). The
  legacy whole-decision body (`{"answer": "…"}`) still works for
  single-question cards, and on a batch it counts as the collapsed first
  question only.
- A question can be left blank, as Conduit's Skip, Skip all and a form's
  unfilled field leave it: a blank `answer` with its `question_id` locks that question
  with an empty answer, which Hermes reads as skipped (relay 0.18,
  capability `clarify-skip`; an encrypted pairing seals the empty answer
  like any other). A blank answer without a question, or for a decision
  with no `questions[]`, is `400 invalid_answer`.
- Duplicate qid answers and released decisions are distinct outcomes:
  `409 already_answered` settles only that qid as answered elsewhere,
  while `410 decision_released` (the native Desktop/TUI path resolved the
  whole clarify) tells Conduit to retire the entire pushed card. An
  unknown qid on a live decision is `400 invalid_question_id`, not a
  missing decision.
- An answer is kept whole or refused, never cut: plaintext is trimmed and
  may be up to 2,000 characters, a sealed answer (`e2e1.…`, encrypted
  pairings) up to 11,000. A longer one is `413 answer_too_large` and the
  question stays open; a sealed answer too short to hold its tag is
  `400 invalid_answer`.
- The structured decision and the notification are independent: when the
  card cannot be delivered (decision_cards disabled, or an oversized batch
  stripped by the APNs size guard, or APNs rejecting the send), the
  ordinary input.needed banner is still delivered and the parked decision
  is marked `deliverable=false`, so the plugin immediately falls back to
  Hermes' native clarify path.
- Bounds: the plugin and relay accept at most 8 questions × 8 choices per
  batch (validation mirrored on both sides). That is the protocol/store
  ceiling, NOT a guarantee that every valid batch fits an answerable card:
  answerable-card capacity is bounded by Apple's ~4 KB APNs payload limit,
  and therefore by the actual byte size of the question and choice text. A
  valid batch whose serialized decision exceeds the payload budget is
  never truncated or split — Hermes is still waiting on every qid, so a
  partial card would collect answers for a batch that can never complete —
  instead the WHOLE structured decision is dropped from the push (plain
  input.needed banner, decision parked `deliverable=false`) and the plugin
  falls back to Hermes' native clarify path.
- The plugin returns the batch to Hermes exactly in the built-in tool's
  result shape (`{"responses": [...]}`, multi-select answers parsed back to
  lists). Protocol provenance comes from the original invocation: a
  one-entry `questions[]` call is batch protocol even though it has a
  single question, while legacy scalar calls keep the scalar result shape.
- Releasing a decision (native path won) is fired off the answer's critical
  path on a daemon thread, so a slow or unreachable relay can never delay
  the user's native answer.
- When the relay or a call answers first, Hermes' own card for the question
  is withdrawn too (`request.cancel` with reason `resolved` in Hermes' app
  gateway, a cancel in a messaging gateway), so it doesn't stay on screen or
  take the chat's next message as the answer to a question already answered.
- A message the user writes in the chat instead of answering withdraws the
  question, as Hermes' messaging gateway does: Hermes' app gateway (Conduit,
  Hermes Desktop) hands it to the turn as a steer, which can't reach the
  model until the question returns, so the chat would sit locked until Stop.
  The plugin ends the wait as soon as the steer arrives (or a message queued
  under `display.busy_input_mode: queue`; one you queue yourself under steer
  or interrupt still runs after the turn), withdraws every card for it
  (`request.cancel` with reason `superseded`), and tells Hermes nothing was
  answered and that the message comes next. A form's answers locked before
  still stand (plugin 0.195.0+).

Known limitation: the relay cannot see answers made natively (Hermes
Desktop/TUI answer through the gateway), and the gateway cannot see relay
answers. Whichever surface completes the WHOLE batch first wins the tool
call; the plugin then releases the parked decision (`DELETE
/v1/decisions/:id`) so late device answers are rejected rather than
reported as accepted. A batch answered partly natively and partly by relay
stays open until the gateway's configured clarify timeout bounds it.

### Decision retention limits

The relay allows up to 32 active unresolved decisions per installation and
1,024 across the relay (`RELAY_MAX_ACTIVE_DECISIONS`). A scalar decision is active until answered or cancelled;
a batch remains active until every question is answered or the decision is
cancelled. Completed and cancelled decisions preserve their answers and locks
for the two-hour decision TTL, within separate retained-record caps of 128 per
installation and 4,096 across the relay (`RELAY_MAX_RETAINED_DECISIONS`).
Active decisions count toward both retained caps. Since settled records stay
for two hours, those retained caps also impose a maximum admission throughput
of 64 records per installation per hour and 2,048 records per hour across the
relay, averaged over a full retention window. Decisions are stored in the data
file and a full batch record can reach about 13 KB, so the relay-wide caps
also bound how large a flood can make that file.

When any limit is full, a new clarify event receives HTTP `429`
`decision_capacity_exceeded`. The relay sends no push and does not consume the
event ID. The shipped plugin sends a `429` again a few times within about 30
seconds (the same event ID, like any other transient failure), then logs the
rejection and gives up; a caller may explicitly retry the same event ID
after capacity becomes available and before the event is accepted. Hermes'
native clarify path remains available, and existing decisions remain
answerable, pollable, and cancellable.

The global limits apply across every installation. Because installation
self-registration is open to anyone with a phone running the app, one actor
can create multiple installations,
occupy the global active and retained pools, and keep refreshing them as
records expire, denying new relay clarifies indefinitely. The relay cannot
identify a shared actor or enforce fairness from installation IDs alone.
Existing answers and Hermes' native clarify path remain available during
saturation; the global caps are a bounded storage tradeoff, not a tenant
fairness boundary.

## Gemini Live tokens

Conduit's Gemini Live voice mode talks to Google directly from the phone, but
the Gemini API key stays on your Hermes host. The plugin adds two routes to the
Hermes dashboard, behind the dashboard's normal auth:

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/gemini-live/status` | `{ok, available, reason?, model}` |
| POST | `/api/plugins/conduit_push/gemini-live/token` | `{ok, token, expires_at, new_session_expires_at, model, websocket_url}` |

Set the key in the profile's `.env` (the same key Hermes' Gemini TTS uses):

```bash
GEMINI_API_KEY=...        # or GOOGLE_API_KEY
CONDUIT_GEMINI_LIVE_MODEL=gemini-4-live     # optional override
CONDUIT_GEMINI_LIVE_API_VERSION=v1alpha      # optional; ephemeral tokens are v1alpha today
```

Each token is a Google ephemeral token: one use, locked to that model, valid
for 30 minutes, and it must open its Live session within a minute. Conduit
asks for a fresh token for every connection, capped at 20 per minute per
profile. The API key itself is never returned or logged. `?profile=<name>` resolves another profile's key, as the
`/api/audio/*` routes do, and fails with 503 rather than falling back to the
default profile if it can't. Restart the dashboard (`hermes gateway restart`)
after updating the plugin so the routes mount.

## Web search for voice lookups

Gemini Live can answer quick questions (weather, news, facts) with a web
search. Instead of Google Search, which Google meters separately, Conduit can
run those lookups on this host's own web search backend: whatever
`hermes tools` set up (SearXNG, Firecrawl, Tavily, and so on). Nothing extra
needs configuring on the plugin side.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/web-search/status` | `{ok, available, reason?, backend?}` |
| POST | `/api/plugins/conduit_push/web-search` with `{query, limit?}` | `{ok, query, results: [{title, url, snippet}]}` |

Results are titles, URLs and snippets only (at most 5), and searches are capped
at 30 per minute per profile. A search that takes more than 20 seconds returns 504, and a backend's own error text stays in the Hermes log: Conduit only sees Hermes' configuration messages (such as "No web search provider configured") or a generic failure. `?profile=<name>` searches with that profile's
backend and keys, as the Gemini Live routes do.

## Memory for voice

Gemini Live can use what this host's Hermes remembers, whichever memory setup
it runs, without Conduit knowing the backend. Both routes are read-only in the
sense that the plugin issues no write calls: no `sync_turn`, no memory tool. A
provider may still keep its own caches or bookkeeping while it recalls. A
saved call is written to memory once it ends instead, as a chat is (see
[Call end](#call-end)).

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/memory/context` | `{ok, available, reason?, provider, recall, context, voice_recall_timeout_ms}` |
| POST | `/api/plugins/conduit_push/memory/recall` with `{query}` | `{ok, available, results}` |

`context` is the built-in `MEMORY.md` / `USER.md` snapshot Hermes puts in its
own system prompt (respecting `memory.memory_enabled` and
`memory.user_profile_enabled`), capped at 8,000 characters. An external
provider named by `memory.provider` (Honcho, Mem0, Holographic, and so on) is
reached through recall instead: its own prompt block mostly describes tools the
voice model can't call. A provider that has the optional `voice_prompt_block()`
method (not part of Hermes' provider interface; Nyx 7.24.1 has it) adds its own
facts for the call's start: they come first, and whole lines of the built-in
notes fill what's left of the 8,000 characters (a line that doesn't fit, a voice
fact included, is left out whole, never cut). If that method fails, answers
something other than text or takes more than 3 seconds, `context` is the
built-in snapshot alone. `provider` is
`"builtin"`, the external provider's name, or `null`. When there is nothing to
use, `available` is false with `reason` `"unsupported"` (a Hermes without the
memory modules) or `"disabled"` (memory off, or nothing stored yet).

`voice_recall_timeout_ms` is the profile's configured deadline for a bounded
voice recall (see below), from 100 to 2,000 ms and 750 ms by default. It is
set with the plugin setting `voice_recall_timeout_ms` (in
`plugins.entries.conduit_push.settings`; Hermes' plugin settings page edits
it). A value outside that range or not an integer keeps 750 ms and logs one
warning.

`recall` is true only with an external provider: the built-in store is already
all in `context`. Then `POST /memory/recall` returns the provider's recall for
`query` (at most 500 characters) as `results`, capped at 4,000 characters.
Without a provider it returns `available: false` and empty `results`, not an
error. Recalls and context reads are each capped at 30 per minute per
profile, time out after 10 seconds (504), and a provider's own error text stays
in the Hermes log. The provider is started once per profile (as the
`conduit_voice` platform, session `conduit-voice`) and restarted when
`memory.provider` changes. Calls into it run one at a time. If one hangs, that
profile's memory routes answer 503 at once until it returns, and other profiles
are unaffected. A voice-facts read that only runs past its 3 seconds isn't
counted as hung: the call starts with the built-in notes, and a recall waits for
that read to finish. `?profile=<name>`
reads that profile's memory, as the other routes do.

A client may opt into a short, whole-result read on the same recall route:

```json
{"query":"What did I say about peanuts?","max_utf8_bytes":400,"timeout_ms":750}
```

`max_utf8_bytes` is an integer from 1 to 4,000; `timeout_ms` is an integer
from 100 to 2,000. Booleans, nulls and numeric strings are not accepted.
Supplying either option enables this bounded mode; an omitted byte limit is
4,000 and an omitted timeout is the profile's `voice_recall_timeout_ms`
(750 ms by default). Requests with neither option keep the existing
4,000-character, 10-second recall contract.

A provider may implement the optional synchronous
`voice_recall_block(query, *, session_id, max_utf8_bytes, timeout_seconds)`
method to choose complete evidence within those budgets. This is an optional
Conduit capability, not a new requirement of Hermes' provider interface. A
provider without it still uses `prefetch()`, but bounded mode returns its
**entire** result only when it fits: it never slices a line, a multiline fact
or a UTF-8 prefix. An oversized result is
`{ok:true, available:false, results:"", reason:"utf8_budget_exceeded"}`;
an empty or whitespace-only one has reason `"empty"`, whatever the budget. A
request whose deadline lapsed before it started is a 504 and uses no quota. The byte limit includes the result's
formatting. A client must leave space for any framing it adds itself—for
example, GPT-Live's 500-byte append limit applies to the whole appended text.

A bounded request may also include a `voice_turn` object. Its `call_id` and
`turn_id` are lowercase UUIDv4 strings. Its `revision` is an increasing positive
integer up to 2^53 − 1. Include the optional `previous_revision` only when the
client queued the preceding utterance's complete memory block in the same call.
A provider declaring the `voice_turn` keyword receives this object and the session
ID `conduit-voice:<call_id>`. Other providers keep the existing recall behavior.
The Dashboard profile and memory-sharing settings still determine access.

The short deadline starts before the executor/profile queue (including the
profile setting read when `timeout_ms` is omitted) and includes provider
initialization and waiting for its call lock. A timeout returns 504
(the HTTP backstop allows 50 ms for delivery) and logs one warning for that
miss. It stops waiting, not the underlying provider thread: that thread keeps
the shared provider lock until it finishes. A short budget expiring does not
label a healthy slow provider as hung. When the provider finishes after the
deadline and the request carried a `voice_turn`, its complete result is kept
for 60 seconds for the next bounded recall of the same call (same profile and
provider, keyed by `call_id`): that turn gets it at once without calling the
provider again, if it fits its byte budget. Results are one-shot and never
shared across calls.

While a bounded voice recall's provider call runs, the plugin marks it under
the profile's `plugin-data/conduit_push/voice-recall` directory. The plugin's
Hermes hook wraps `MemoryManager._prefetch_provider` (inside the room-memory
guard, so a suppressed turn recall never waits) and makes a concurrent agent
turn's external-provider recall wait for that marker (bounded to 3 seconds;
stale markers after 5 seconds are ignored), so the tighter voice deadline
gets the shared remote reranker to itself instead of both recalls contending
for it (issue 5032). The builtin memory store is local and never waits. A
host with no shared Hermes `MemoryManager` or no usable profile directory
simply skips this wait.

Bounded and ordinary reads use the same per-profile cache, 30/minute recall
quota, in-flight cap, private-error handling and read-only route. These
options do not by themselves trigger automatic recall in an existing client
or confirm that a voice model applied the result.

## Personality for voice

Conduit's voice modes can keep the agent's personality without reading stage
directions or emoji aloud.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/personality` | `{ok, available, text}` |

`text` is the profile's `SOUL.md` as Hermes itself loads it (`load_soul_md`,
with its injection scan and legacy-protocol stripping), capped at 8,000
characters. `available` is false with empty `text` when there is no
`SOUL.md`, it is empty, or the Hermes is too old to have `load_soul_md`.
Reads are capped at 30 per minute per profile, unexpected errors are reported
by type only, and `?profile=<name>` reads that profile's `SOUL.md`.

When Conduit delegates a spoken turn to Hermes, the plugin's `pre_llm_call`
hook sees Hermes' voice-live note on that turn and adds one line to the user
message: keep the usual personality through word choice and tone, but write
only words meant to be spoken, with no stage directions or narrated actions,
no sound effects, no emoji, and no markdown. Other turns are left alone.

## Qwen Live tokens (plugin 0.75+)

Qwen Live is a separate provider beside Gemini Live in Conduit's phone, Watch
and CarPlay pickers. Both can be set up at once, and switching between them in
Conduit needs no environment change or gateway restart. Like Gemini Live,
call audio goes from the device straight to Alibaba Cloud (DashScope), and the
DashScope API key stays on your Hermes host.

Set these in the profile's `.env`:

```dotenv
DASHSCOPE_API_KEY=your-model-studio-key
CONDUIT_QWEN_LIVE_WORKSPACE=your-workspace-id
CONDUIT_QWEN_LIVE_REGION=cn-beijing          # or ap-southeast-1 (Singapore)
CONDUIT_QWEN_LIVE_MODEL=qwen3.8-omni-flash-realtime
CONDUIT_QWEN_LIVE_VOICE=Tina
```

The key and workspace must belong to the region. The model must be a Qwen
Realtime model, and the voice a plain voice name (letters, digits, `-`, `_`,
up to 64 characters); the host voice is only a default that Conduit's Qwen
settings can override without touching Gemini's voice.

| Method | Path | Returns |
|---|---|---|
| `GET` | `/api/plugins/conduit_push/qwen-live/status` | `{ok, provider: "qwen", available, model, token_plan?, reason?}`; `reason` is `no_api_key` without `DASHSCOPE_API_KEY`, or says which setting is wrong |
| `POST` | `/api/plugins/conduit_push/qwen-live/token` | `{ok, provider: "qwen", token, expires_at, model, websocket_url, voice, token_plan}` |

Each token is a DashScope temporary API key (`POST /api/v1/tokens`, valid for
2 minutes) for one connection; Conduit sends it in the WebSocket upgrade
header, never in the URL. Both routes take `?profile=` like the Gemini ones,
answer `no-store`, and are rate limited per profile separately from Gemini. A
pay-as-you-go mint that fails is an error: it never falls back to Gemini or
returns the permanent key (a plan key on its own host is the one exception,
below). There is no host-wide provider switch.

### On a Bailian (百炼) Token Plan

A Token Plan key (it starts with `sk-sp-`) serves Hermes' Alibaba models and
Qwen Live alike: put it in `DASHSCOPE_API_KEY`, the key Hermes' `alibaba`
provider reads (with `DASHSCOPE_BASE_URL` set to the plan's
`/compatible-mode/v1` address), and Qwen Live calls the plan's realtime model.
No workspace is needed; the region is `cn-beijing`, the plan's only one.

```dotenv
DASHSCOPE_API_KEY=your-token-plan-key
CONDUIT_QWEN_LIVE_MODEL=qwen-audio-3.0-realtime-plus   # the default on a plan
CONDUIT_QWEN_LIVE_VOICE=longanqian                     # the default on a plan
```

Calls go to `wss://token-plan.cn-beijing.maas.aliyuncs.com/api-ws/v1/realtime`
on `qwen-audio`, which speaks the plan's own voices (`longanqian`,
`longanlingxin`, `longanlingxi`, `longanxiaoxin`, `longanlufeng`, or a cloned
voice id) and takes voice only, so Conduit's call screen shows no Camera there.
The token route asks the plan's host for a temporary key first. Alibaba
documents those for pay-as-you-go keys only, so when the plan refuses one
(an HTTP 4xx other than 429), the route returns the plan key itself for that
host, marked valid for 2 minutes, so each reconnect asks again (Eric's ruling,
2026-12-16). Conduit sends a plan key only to the plan's host, in the upgrade
header. A busy or failing plan (429, 5xx, no answer) is an error, as above.
A pay-as-you-go key is never handed out.

On the Watch, a grant asks for `qwen_live_token` instead of `live_token` (see
Apple Watch lookups and jobs). Saved Qwen calls use the `qwen-live` engine;
Gemini calls keep `gemini-live`. Conduit asks for consent to Alibaba Cloud
separately from Google, and Qwen calls use Hermes web search for lookups.

## GPT-Live on a ChatGPT subscription

This is the host half of [hermes-agent#108940](https://github.com/NousResearch/hermes-agent/pull/108940),
shipped in the plugin so Conduit doesn't wait on the upstream merge. It lets a
GPT-Live voice session bill your ChatGPT/Codex subscription instead of an OpenAI
API key. First sign in on the Hermes host with `hermes auth` and choose OpenAI Codex.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/gpt-live/status` | `{ok, auth, available, reason, model, voice, source, api, nous}` |
| POST | `/api/plugins/conduit_push/gpt-live/session` | `{ok, auth, session: {id}, transport: {type, sdp}, source, voice, briefing_applied, briefing_clipped, greeting_applied}` (plus `briefing_rest` when the session took only part of the briefing, `model` on the API and Nous paths, and `events: "ga"` for a call on Codex's GA endpoint, and `voice_instructions` when the session didn't take the briefing and the profile sets `voice.gpt_live.instructions`, and `release_id` on Nous credits) |
| POST | `/api/plugins/conduit_push/gpt-live/release` | `{ok, outcome}` for `{"release_id": ...}`: ends a call on Nous credits. `outcome` is `closed`, `unconfirmed` (the gateway settles it itself) or `unknown` (not an open call of this profile) |

The session route takes `{"sdp": "<WebRTC offer>", "history": [...], "voice": "cove", "briefing": "..."}` (history
optional, last 40 items kept; voice optional and, when given, used instead of `subscription_voice`: a built-in voice's name, or the ID of a custom voice made in your OpenAI account (`voice_…`, capability `gpt-live-custom-voice`), which API-billed calls run on `gpt-live-1.1` unless `model` is set; briefing optional, up to 65,536 characters (32,768 before 0.52.1), so the model has Conduit's rules before it speaks: on the API path it's added to the session instructions; on the subscription (0.164.5+) it's the first seeded item, a developer message, because gpt-live-1-codex doesn't read the instructions, and Codex allows the seeded items (briefing and history together) 8,192 estimated tokens, so the history keeps its newest turns within about 2,000 of them and what Hermes remembers is cut first, then the persona (`briefing_clipped` says so), then the history goes; when Conduit's rules and the call's own blocks still don't fit, the session takes as much of them as fits, from the start, with the language rule, and `briefing_rest` holds the rest, for Conduit to send after the start; `briefing_applied` is false when the briefing isn't in the session, and Conduit then sends it whole as context after the start; greeting optional: absent, the model is told to stay silent until the user speaks; `""` or text (up to 200 characters), Conduit opens the call with its own greeting turn; call_opening optional (0.17.1+): `true` for a call Hermes placed, which Conduit opens with its own turn saying why it rang. `greeting_applied` is always false since 0.130.4: the model no longer speaks first from its instructions (it stays silent until the session idles out), so Conduit's speakable turn is every call's opening) and returns the SDP answer plus the `voice` it used. The plugin posts the
offer to the Codex voice service with the host's Codex OAuth token and ChatGPT
account id; neither is ever returned to Conduit or logged (a failure in Hermes' own exchange logs only its exception type).
ChatGPT is moving accounts to Codex's GA Live endpoint
(`/backend-api/codex/live/sessions`) one at a time. When the old endpoint
turns an account away with "GA Live requests must use …", the plugin starts
the call on the GA endpoint instead, with the history alone: a GA session
replaces the request's instructions with its own, so the answer says
`events: "ga"` and `briefing_applied: false`, and Conduit speaks the GA events
and sends the briefing as `session.instructions.append` once the call starts
(Conduit issue 2236). A bare HTTP 404 from the old endpoint, with no such
sentence, tries the GA endpoint too (0.248.2, notifier issue 1426); when that
one turns the account away as well, the error says ChatGPT didn't offer
GPT-Live to the account and names both statuses. Status only checks that a
sign-in exists; the account's voice entitlement is checked when a call starts.
A sign-in, quota or connection failure is an error: **it never falls back to
API billing**. Sessions are capped at 10 per minute per profile.

Optional settings in the profile's `config.yaml`, the same keys upstream uses:

```yaml
voice:
  gpt_live:
    subscription_model: gpt-live-1-codex
    subscription_voice: cove
    instructions: ""   # extra persona sentences
```

`instructions` reaches a call on either billing path. On the API path it joins
the session's instructions. Neither Codex endpoint reads those on a ChatGPT
plan, so there the plugin puts it in Conduit's briefing instead, just before
the language rule and outside the persona's 8,000-character cap (up to 4,000
characters of its own): in the seeded briefing on the old endpoint, and as
`voice_instructions` in the session answer on the GA one (or whenever the
session didn't take the briefing), which Conduit sends with its briefing after
the start (Conduit issue 4846).

When the host's Hermes ships the same exchange, both routes hand the request to
Hermes (`source: "hermes"`) and keep serving the same URLs, so Conduit needs no
change. `voice.gpt_live.auth` is Hermes desktop's setting: it never decides who
pays for a call here. The only thing read from it is that `nous` allows calls on
Nous credits. A session request is billed to the subscription unless it names
the API key or Nous credits itself (below).

### GPT-Live on an OpenAI API key (plugin 0.22+)

Conduit can also start GPT-Live on the host's OpenAI API key, through the
public GPT-Live API (`POST /v1/live/sessions`, the same one Hermes desktop's
`voice_chat_mode: gpt-live` uses). OpenAI bills that per minute of session
time (see OpenAI's pricing for `gpt-live-1`); the ChatGPT subscription is not
used. Background jobs still run on Hermes' own model, as they do on the
subscription.

The two paths are kept apart so nobody is billed for the one they didn't
choose:

- **Conduit has to ask for it by name.** The session route takes
  `"billing": "api"`; a request without `billing` (every Conduit before this
  feature) or with `"billing": "subscription"` is a subscription call. Any
  other value is a 400.
- **The profile has to allow it.** `voice.gpt_live.conduit_api_billing: true`
  turns it on; anything else (missing, `false`, `"true"`, `1`) keeps it off
  and the request is a 403. An OpenAI key that is set for speech-to-text or
  TTS is not enough on its own.
- **No fallback, either way.** A failed subscription call never becomes an
  API call, and a failed API call never becomes a subscription call. Every
  API-path error says the subscription was not used.
- **`auth` says which path ran.** The session answer carries `"auth": "api"`
  or `"auth": "subscription"`. Conduit drops the call before any audio when it
  doesn't match what it asked for.
- **A daily cap.** A profile may start `voice.gpt_live.conduit_api_daily_calls`
  API-billed calls per day (default 20; `0` turns API calls off, a 403). A
  call OpenAI refuses or never answers (a rejected key, an outage) gives its
  slot back; once OpenAI has said yes, the slot stays counted even if its
  answer turns out unusable or is cut off mid-read, since a billed session may have started.
  The count is persisted per profile (owner-only JSON under the profile's
  plugin data directory, synchronized across worker processes with a file
  lock): it survives dashboard restarts, coordinates across dashboard worker
  processes, and resets each UTC day.
- **What the host can't cap.** The cap counts calls started, not minutes.
  Once a call is set up, its audio runs between Conduit and OpenAI without
  passing through this host, so the host can't end a call or see how many are
  open. Call length is limited by Conduit (a per-call time limit, 20 minutes
  by default), which is a client-side control: set a spending limit on the
  OpenAI key itself if you need a hard ceiling.

```yaml
voice:
  gpt_live:
    conduit_api_billing: true      # allow API-billed calls from Conduit
    conduit_api_daily_calls: 20    # per profile per day
    model: gpt-live-1              # the API path's model and voice
    voice: marin                   # marin, cedar, quartz, ripple, vesper, willow, ... or a custom voice's ID
    # api_key: sk-...              # else VOICE_TOOLS_OPENAI_KEY / OPENAI_API_KEY
    # base_url: https://api.openai.com/v1
```

The key is resolved the way Hermes desktop resolves it
(`voice.gpt_live.api_key`, then `VOICE_TOOLS_OPENAI_KEY`, then
`OPENAI_API_KEY`) and is never returned to Conduit or logged. `base_url` must
be an https URL with a host and no query or fragment. The shared keys only
ever go to `api.openai.com` on the standard port: a `base_url` on any other host needs its own
`voice.gpt_live.api_key`. Only OpenAI's GPT-Live contract is supported; other
services behind `base_url` (Azure Foundry, say) are untested and may expect a
different auth header.

OpenAI's answer doesn't echo the session, so on the API path
`briefing_applied` and `voice` say what the plugin sent,
not what OpenAI confirmed. A 401 from OpenAI is reported as a rejected key and
a 429 is passed on as a 429; neither carries OpenAI's response body. The status route reports the API path under its own key, leaving
the top-level fields the subscription's:

```json
{"ok": true, "auth": "subscription", "available": true, "...": "...",
 "api": {"auth": "api", "enabled": true, "available": true, "reason": null,
         "model": "gpt-live-1", "voice": "marin", "daily_limit": 20, "host": "api.openai.com"}}
```

The Apple Watch's GPT-Live bridge never uses the API key.

### GPT-Live on Nous credits (`billing: "nous"`)

The third billing: the call runs on the profile's Nous credits, through the Nous
tool gateway Hermes itself uses for GPT-Live. It needs a Hermes with that route
and a paid Nous login on the host (`hermes auth add nous`). The plugin reads the
login with Hermes' own `speech.voice.live._nous_login` (its entitlement check and
token refresh) and sends the offer to the gateway's `POST /v1/live/sessions`. The
token is never returned to Conduit or logged.

- **Only when Conduit asks and the profile allows it.** A request must say
  `"billing": "nous"`, and the profile must either have chosen Nous credits for
  GPT-Live in Hermes (`voice.gpt_live.auth: nous`) or set
  `voice.gpt_live.conduit_nous_billing: true` (`false` turns it off either way).
  A request that names no billing, or another one, never spends Nous credits.
- **No fallback, and `auth` says `"nous"`.** A failed Nous call is an error, and
  no other call becomes a Nous call. Conduit drops a call whose `auth` isn't the
  billing it asked for.
- **Billed per second until it's closed.** Conduit names each start (`start_id`,
  8 to 64 letters, digits or dashes, never used twice; the answer repeats it as
  `release_id`) and
  sends that name to `/gpt-live/release` at hang-up. The plugin closes the
  session on the gateway, once, with the login that opened it. A call ended
  before its answer arrived, or one that starts after the request timed out, is
  closed as soon as it opens. A close that never comes (a crash, no network) is
  settled by the gateway's own sweep, a few minutes later.
- **A daily cap of its own.** `voice.gpt_live.conduit_nous_daily_calls` (default
  20; `0` allows none) counts apart from the API key's. A session closed before
  any audio ran on it (a Watch call that has to connect a second way, a start
  that timed out) doesn't count once the gateway confirms the close.
- **Model and voice** are `voice.gpt_live.model` and `voice.gpt_live.voice`, else
  Hermes' defaults for Nous (`gpt-live-1.2`, `cedar`).

```yaml
voice:
  gpt_live:
    conduit_nous_billing: true     # not needed with auth: nous
    conduit_nous_daily_calls: 20   # per profile per day
```

The status route reports it under its own key, beside `api`:

```json
{"nous": {"auth": "nous", "enabled": true, "available": true, "reason": null,
          "model": "gpt-live-1.2", "voice": "cedar", "daily_limit": 20}}
```

The Apple Watch's bridge uses the ChatGPT subscription unless the iPhone's grant
says `"audio_billing": "nous"`; the grant's answer repeats the billing, the Watch
is told it when the call starts, and this host closes the session itself. There
`audio_limit_minutes` (0 for none) ends the call on this host, reconnects
included.

## Grok Live on a SuperGrok subscription

Grok Live is xAI's realtime voice model. Conduit reaches it through a socket on
this plugin: the plugin opens `wss://api.x.ai/v1/realtime` with the host's xAI
credential and relays frames both ways without reading or changing them. The
credential is the host's SuperGrok sign-in (`hermes auth add xai-oauth`) or, without one, `XAI_API_KEY`. That's the same order Hermes uses for its
other xAI endpoints, and neither credential is ever sent to Conduit or logged.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/grok-live/status` | `{ok, available, reason, auth, model, voice, transport}` |
| WebSocket | `/api/plugins/conduit_push/grok-live/socket` | xAI realtime events, relayed |

The socket takes the dashboard's own WebSocket credential (`?ticket=`, as
`/api/audio/speak-stream` does) and an optional `?profile=`. `auth` in the status
says which credential would be used: `subscription` or `api_key`. When the
plugin or xAI refuses a call, the socket closes with a reason Conduit shows:

| Code | Meaning |
|------|---------|
| 4401 | Dashboard auth failed (past 30 refusals a minute on the host, refused upgrades get a bare HTTP 403 instead) |
| 4503 | No xAI credential on the host, or its SuperGrok sign-in couldn't be read |
| 4400 | xAI refused the credential or the call, or closed it with one of its own 3000-4999 codes (named in the reason) |
| 4429 | Too many connections (10 per minute or 3 open per profile, 8 open on the host), or xAI rate limiting |
| 4502 | xAI unreachable, the connection to xAI dropped, or the host timed out reading its xAI sign-in (retryable) |
| 4500 | Grok Live failed on the host, e.g. it can't scope the profile (see the dashboard log) |

A call idle for 60 seconds closes with 1000 "Idle for too long", so a phone
gone without a close lets go of its slot. Idle means nothing from Conduit,
nothing from xAI but its `ping` events (every 10 s), and Grok's audio played
out: xAI sends a long reply 10-20 times faster than it plays while Conduit
holds its microphone back on the speaker, so the relay sizes each audio delta
from the session's output format (24 kHz PCM16 unless named) and waits for it.
A barge-in ends the wait. Earlier plugins counted only Conduit's frames, and an
answer longer than a minute was cut off (issue 1737).

Frames from Conduit over 256 KiB close the socket with 1009. The dashboard's
server reads a whole frame before the plugin sees it, so its own WebSocket size
limit (uvicorn's `ws_max_size`, 16 MiB by default) is what bounds memory per
frame; only a signed-in dashboard client can send one.

Optional settings in the profile's `config.yaml`:

```yaml
voice:
  grok_live:
    model: grok-voice-latest   # or CONDUIT_GROK_LIVE_MODEL in .env
    voice: eve
```

## Your own speech server (plugin 0.39+)

Conduit's Classic voice can listen through a speech server you run yourself,
so your voice is recognized on your own machines. Any server that speaks the
OpenAI Realtime WebSocket protocol works, for example Hugging Face
[speech-to-speech](https://github.com/huggingface/speech-to-speech)
(`speech-to-speech serve`) or the one Hermes Live Voice's local mode starts.
It can run on another machine (an LXC, a GPU box, a Mac on your network).

Conduit never connects to it directly. This plugin relays Conduit's realtime
events to the server and back, adding only `Authorization: Bearer <api_key>`
when a key is set. A server that sends each reply frame under both of OpenAI
Realtime's names for it (the beta's `response.audio.delta` and the GA's
`response.output_audio.delta`) has the copies under the name it used second
left out, so nothing is said twice (plugin 0.178.1). The phone and Watch keep
talking to Hermes alone, so the speech server never needs to be exposed
outside your network.

Set it per profile in `config.yaml` (Conduit's Voice settings write the same keys):

```yaml
voice:
  speech_server:
    url: ws://192.168.1.20:8765/v1/realtime   # http(s) works too; a bare host gets /v1/realtime
    api_key: ""                               # optional, for a server behind an auth proxy
    api_key_file: ""                          # optional: read the key from this file instead
    drive_turns: false                        # true: Hermes answers on a server with a model of its own (plugin 0.173+) A YAML boolean, not 1.
    transcription_model: ""                   # optional, with drive_turns: the model the server transcribes with
    model: ""                                 # optional: the model the address asks for (?model=), unless it names one (plugin 0.174+)
    voice: ""                                 # optional: the voice each session is set to (plugin 0.174+)
```

`api_key_file` names a file holding the key (an absolute path, or one starting
with `~`; at most 16 KiB of UTF-8 text), read again on every connection, so a
key that rotates on disk (a Kubernetes projected service-account token, a
secret a sidecar refreshes) is always current. `api_key` wins when both are
set. A file that's set but can't be used (missing, empty, not a regular file)
is an error, never "no key"; the reason goes to the Hermes log.

Plain `ws://` is only allowed for loopback, private, link-local and Tailscale
addresses or LAN-style names (`localhost`, single-label names, `.local`, `.lan`,
`.internal`, `.home.arpa`, `.ts.net`). A public host needs `wss://`. Names are
judged by their shape and not resolved, so this is a guard against mistakes,
not a security boundary.
speech-to-speech has no authentication of its own, so keep it on your network.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/speech-server/status` | `{ok, configured, available, url, has_key, drive_turns, model, voice, transcription_model, reason}` |
| POST | `/api/plugins/conduit_push/speech-server/test` | `{ok, connected, url, latency_ms, event, abilities, reason}`: dials the server from the host and waits for its first event |
| GET | `/api/plugins/conduit_push/speech-server/presets` | `{ok, presets}`: the known servers Conduit can fill the settings in for (plugin 0.174+) |
| WebSocket | `/api/plugins/conduit_push/speech-server/socket` | OpenAI Realtime events, relayed |

The socket takes the dashboard's WebSocket credential (`?ticket=`) and an
optional `?profile=`. Close codes: 4503 not configured or invalid URL, 4401
dashboard sign-in required, 4429 rate limited, 4400 the server refused, 4502
unreachable or dropped (retryable), 4500 the relay failed on the host, 1009 a
frame over 256 KB. A call idle for 60 seconds is closed with 1000 "Idle for
too long", as the Grok Live socket's is: idle means nothing from Conduit, nothing
from the server but its `ping` events, and the audio the server sent already
played out (the server sends a long reply faster than it plays, while Conduit
holds its microphone back).

## Local Live: live calls through your own voice server (plugin 0.42+)

The same speech server can run whole live calls. speech-to-speech listens,
decides when you've finished, and speaks the reply, asking an
OpenAI-compatible "model address" for the words. Point that model address at
this plugin and Hermes answers each turn in the chat the call belongs to, with
that chat's profile, tools and memory. The call's audio goes through the
relay above.

1. Set the speech server above (Conduit's Voice settings do it).
2. In Conduit's Local Live settings, copy the model address and key, or read
   them from `GET /local-live/status`. The model address is your dashboard's
   address plus `/api/plugins/conduit_push/local-live/v1`, so the voice
   server has to reach the dashboard the way your phone does (LAN, Tailscale
   or a public domain).
3. Start speech-to-speech with the chat-completions backend:

```bash
speech-to-speech serve --llm_backend chat-completions \
  --responses_api_base_url https://<your dashboard>/api/plugins/conduit_push/local-live/v1 \
  --responses_api_api_key <key from Conduit> \
  --model_name conduit --stream_batch_sentences 1
```

The model routes take that key as a bearer token instead of the dashboard
sign-in, through Hermes' token-route seam
(`hermes_cli.dashboard_auth.token_auth`). The key works on those two routes
only. A Hermes without the seam reports Local Live unavailable, and so does a
public dashboard with no other sign-in provider. A key is per profile and
names its profile. Rotating it stops the old one at once in the dashboard's process (other processes accept it for up to 30 seconds, until their cache expires).

The model name is ignored, and only the newest user message is used, since
Hermes keeps the history. One live call per profile at a time: a turn goes to
the profile's newest Local Live socket. With no call open, the routes answer a
fixed line, so the server's warmup request succeeds.

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/local-live/status` | `{ok, available, reason, model_path, model_name, api_key, speech_server, in_call, last_request_at, answers_alone}`; `api_key` is null, and no key is made, until the profile has a speech server set (0.249.0) |
| POST | `/api/plugins/conduit_push/local-live/key` | `{ok, api_key}`: a new key; 409 until the profile has a speech server set |
| WebSocket | `/api/plugins/conduit_push/local-live/socket` | the speech server relay, plus turn frames |
| POST | `/api/plugins/conduit_push/local-live/v1/chat/completions` | OpenAI chat completions (streaming or not), key auth |
| GET | `/api/plugins/conduit_push/local-live/v1/models` | `{object: "list", data: [{id: "conduit"}]}`, key auth |

Turn frames on the socket, beside the relayed realtime events:

- plugin to Conduit: `{"type": "conduit.turn", "turn_id", "text"}`, and
  `{"type": "conduit.turn.cancel", "turn_id"}` when the server stops listening
  (you talked over the reply) or a newer turn starts.
- Conduit to plugin, never forwarded: `{"type": "conduit.turn.delta",
  "turn_id", "text"}`, then `conduit.turn.done` or `conduit.turn.error`.
  A turn with no frame for 90 seconds ends.

`/local-live/socket?mode=speak` is Classic voice's reply voice: Conduit sends
each reply sentence as a user `conversation.item.create` plus
`response.create`, and the model route reads that text back unchanged, so
the server speaks Classic's replies in its own voice. Classic then uses one
server for listening and speaking. While the reply plays, Classic may open
its listening socket too, so start the server with `--num_pipelines 2`.

### Voice on a profile the dashboard didn't start with (plugin 0.93+)

Since Hermes 0.22.3, a dashboard that serves several profiles runs each
profile's plugins, except the one it started with, in a plugin host of its
own (Hermes' PLG-3), whatever `plugins.isolation` says. A request goes there
when its `?profile=` names such a profile. The host only carries plain
request/response HTTP: Hermes refuses a plugin's WebSockets there (HTTP 501),
and the host has none of the dashboard process's state. On those profiles
Local Live, Classic voice on your speech server, Grok Live and Watch calls
would fail, and Local Live's status would say "Local Live runs in the Hermes
dashboard". So would the routes that work with the chats the dashboard's
gateway runs: a takeover would judge claims by the host's pid, and Desktop
views would find no gateway.

This is a workaround until Hermes' plugin host carries WebSockets
(NousResearch/hermes-agent#140051). The voice and Watch routes take the
profile as `?conduit_profile=` instead: Local Live's status, key and socket,
the speech server and Grok Live sockets, and `/watch-tools/grant`,
`/watch-tools/revoke`, `/watch-tools/memory-off`, `/watch-audio/status`, `/sessions/takeover`
and `/sessions/desktop-views` (Conduit sends it to
`/watch-audio/prepare` too, which isn't per profile, so the Watch's audio
runtime is made in the dashboard). Hermes doesn't route on that parameter, so the request stays in the dashboard
process, and the route scopes itself to the profile as Hermes would for
`?profile=`. It first asks Hermes' own consent check in that profile, so a
profile that turned the plugin off gets 404. A Hermes Desktop ticket acts for
its own profile only, so a request carrying one for another profile gets 403,
whichever of the two parameters names it. When the request
also sends `?profile=`, the two must name the same profile (400 otherwise).
The capabilities route lists `dashboard-profiles`, and Conduit sends
`?conduit_profile=` only to a plugin that lists it.

What belongs to the whole installation answers the dashboard's owner only, and
a Hermes Desktop ticket for one profile gets 403: which Hermes in a
group room are your own and which replies there push (`/rooms/own-peers`,
`/rooms/pushes`), the dictation list, and restarting the dashboard.

So does `POST /self/update`: another profile's update asked with `?profile=`
lands in that profile's plugin host, which restarts neither the gateway nor
the dashboard and doesn't know the profile, so its update ended
`restart_needed` with the dashboard still on the old plugin and nobody heard
how it ended. With `?conduit_profile=` the update runs in the dashboard
itself, both restarts included, and tells that profile. Conduit sends it there
only to a plugin that lists `update-dashboard-profiles`.

With an older plugin or Conduit, run a dashboard for each profile instead
(`hermes --profile <name> dashboard` on its own port, saved in Conduit as its
own dashboard): that profile is then the one the dashboard started with. In a
plugin host, Local Live's status says so and suggests the same.

### Hermes answers on a speech server with a model of its own (plugin 0.173+)

A hosted realtime model (OpenAI Realtime, Alibaba's Qwen realtime, any server
that speaks the OpenAI Realtime protocol and answers by itself) never asks the
model address for a reply and never refuses automatic responses, so left alone
it talks to the user with its own model and Hermes gets no turn. With
`voice.speech_server.drive_turns: true` (the "Hermes answers" switch in
Conduit's speech server settings) the plugin runs every turn instead, and the
server only listens and reads aloud:

- A Local Live call is in read-back (the next section) from its first
  `session.update`, on the phone's socket and the Watch's bridge: automatic
  responses go off without waiting for a refusal. Agent mode, the fast model,
  job hand-offs and talking over the reply all work as they do there.
- The server is told it is the voice, not the one answering: the session's
  `instructions`, and each sentence's `response.create`, say to read the text
  aloud exactly as written. A `session.update` that already carries
  instructions keeps them.
- A response the server starts by itself (one that doesn't honour
  `create_response: false`) is cancelled and nothing of it reaches the call;
  the reply's sentences wait for its end, 2 s at most. One that started while
  a sentence was on its way, which the server answers with
  `conversation_already_has_active_response`, is cancelled when that error
  arrives and the sentence said after it. On a server that never echoes the
  mark below, a little of that response's audio can reach the call first.
- Each sentence carries a mark (`response.metadata`, `{"conduit": "say"}`).
  Once the server has echoed it on a `response.created`, a response that
  starts without it while a sentence waits is the server's own, and is
  cancelled before any of its audio reaches the call. A server that refuses
  a sentence over the mark gets it again, and the ones after, without it.
- Classic voice on the server gets the same instructions on its listen and
  speak sockets, so a hosted model reads Hermes' reply instead of answering it.
- `transcription_model`, when set, is asked for in the session
  (`audio.input.transcription`, or `input_audio_transcription` on a session in
  the older shape): some hosted servers send no transcripts until a model is
  named. The plugin starts a turn on each
  `conversation.item.input_audio_transcription.completed`.
- The check below still applies: a server whose transcripts of two sentences
  in a row don't match them is answering, not reading, and the call ends with
  that reason.

### A speech server is settings, not code (plugin 0.174+)

What a server needs beyond its address is three optional names, so a new
OpenAI Realtime server needs no plugin change:

- `model` goes on the address as `?model=`, unless the address already
  names one. The status's `url` is the set address as `ws(s)://` with its
  path, without the model the dial adds.
- `voice` is set on every `session.update` that goes to the server
  (`session.audio.output.voice`, or `session.voice` on a session in the older
  shape), on Classic's sockets and Local Live calls, the Watch's included,
  whether or not Hermes answers. A frame that names a voice keeps it.
- `transcription_model`, as above.

The servers Conduit offers by name are a file,
`dashboard/speech_server_presets.json`, served by `/speech-server/presets`.
An entry has an `id` and a `name`, a `url` (complete; Conduit gets it as it
is dialed, `ws(s)://` with the path) or a
`url_hint` (an example to finish, such as one with a workspace in it),
`needs_key`, `drive_turns` (the server has a model of its own, so Hermes
answers is the setting to start from), and optionally `model`, `models`,
`voice`, `voices`, `transcription_model` and `docs_url`. Picking one writes
those into `voice.speech_server`; nothing else knows about presets, so a
server that isn't listed works the same once its fields are filled in. An
entry whose `url` can't be dialed, or that has no name, is left out.

The test's `abilities` is what the server's first event says about it:
`{model, voice, answers_alone}`, each null when the event doesn't say.
`answers_alone` is true for a server that names a model and whose turn
detection starts responses, which is the kind Hermes answers is for; Conduit
offers the switch there without waiting for a call.

`speech_server.drive_turns` in the status routes says whether the switch is
on. Local Live's status has `answers_alone`: true once a call's response
ended with the model address not asked since the call began and the switch
off, which is how Conduit knows to offer it.

### A speech server whose own model answers (plugin 0.175+)

`voice.speech_server.own_model: true` (a Boolean, Conduit's "The speech
server's own model answers" switch under Live > Local) has a hosted realtime
model hold a Local Live call in agent mode itself, the way Grok Live's does.
When the phone's call brings its agent setup (`conduit.agent`, which a
current Conduit sends before the `session.update`), the plugin sends the
server one `session.update` with the call's instructions and tools, the set
voice and transcription model, and the call's own turn detection, so the
server starts and interrupts its responses. From there:

- The server's audio, transcripts and responses pass to the call unchanged.
- A function call the server's model makes (`response.output_item.done` or
  `response.function_call_arguments.done`, once per `call_id`) goes to the
  phone as `conduit.tool.call`, and the phone's `conduit.tool.result` goes
  back as a `function_call_output` item, followed by one `response.create`
  once every call of the response has answered and no response is running.
- `conduit.agent.note` becomes a user item the model keeps without answering.
- The readiness check is still the phone's own turn. Its greeting, when
  there is one, is read aloud as written (an out-of-band `response.create`
  with the read-aloud instructions).

A call that brings no agent setup (Classic's hands-free option, Classic's
listen and speak sockets, the Watch) is run as with `drive_turns`: the
plugin runs the turns and the server reads the replies aloud, so the server's
model never answers without the call's instructions. The fast model isn't
asked on either kind of call. The status routes report
`speech_server.own_model`, and Local Live's `answers_alone` stays false while
it is on.

### Local Live on a read-back speech server (plugin 0.50+)

Some speech servers only listen and read text aloud, with no model of their
own: a response reads back the user text it's given, and a session that asks
for automatic responses (`turn_detection.create_response: true`) is refused.
The farm's fleet voice adapter is one. Such a server never asks the model
address for a reply, so the plugin runs the call's turns on the relay instead
(capability `local-live-read-back`), on the phone's socket and the Watch's
bridge alike:

- When the server refuses automatic responses for that reason
  (`realtime_live_unavailable`, or an error naming
  `turn_detection.create_response`), the plugin sends the call's
  session.update again with `create_response` and `interrupt_response` off.
  Conduit never sees the refusal.
- Each finished transcription (`conversation.item.input_audio_transcription.completed`)
  starts the call's turn, as the model address would. The readiness check's
  marker and a typed turn do too, so neither is read aloud.
- In agent mode (below) the call's fast model answers that turn instead of
  Hermes, exactly as on the model address: its words are read back the same
  way, its tool calls go to Conduit, and talking over it stops it. The
  readiness check stays Conduit's own turn, and with no fast model set, or
  one that fails before saying anything, the words go to Hermes after the
  "isn't answering" line (plugin 0.151.0). The Watch's bridge has no agent
  mode, so it keeps one Hermes turn per utterance.
- The reply, as it streams, goes back in sentences, one read-back
  `response.create` (inline input) per sentence, one at a time. The first
  sentence goes as soon as it ends; later ones join until they're 40
  characters, and text that waits 1.2 s goes anyway.
- Conduit sees one response per reply, however many sentences it takes, with
  its transcript spaced between them, and an empty reply as a response that
  begins and ends.
- A response the server starts on its own while a turn is open (a filler it
  says while Hermes works, as ConvFill does) plays on the call and opens the
  reply: its id is the reply's, the reply's sentences wait for its
  `response.done` and follow it spaced, and talking over it or the call's
  `response.cancel` stops it like a sentence (plugin 0.134.8).
- When the user starts speaking over the reply (`input_audio_buffer.speech_started`),
  the call stops playing it at once: the plugin cancels the server's response,
  drops its late audio, and ends the call's response as cancelled. Hermes' turn
  goes on until the speech is transcribed: words let it go and start a new
  turn, and a sound that transcribes to nothing has the reply go on, as a new
  response, from the sentence the user was hearing (estimated from the audio
  sent, so a reply the server had finished but the call was still playing comes
  back too). A server that says nothing of a noise gets the reply back 5 s
  after its `input_audio_buffer.speech_stopped`, or after the call's microphone
  went quiet when it doesn't send that either (Hugging Face speech-to-speech
  with faster-whisper); a microphone still loud after 10 s lets the turn go. A
  sentence noises keep cutting is said three times at most, then skipped. While nothing of the reply has been said yet, its first
  sentence waits the same way (10 s at most) and nothing is cancelled.
- The call's own `response.cancel` (the Interrupt button) stops the reply
  the same way and lets its turn go. It reaches the server even when no
  sentence is in progress: one the server finished may still be playing on
  the phone, and a server that keeps its microphone shut until its audio
  has played opens it again. A server's error saying there was nothing to
  cancel stays with the plugin.
- A cancelled response the server says nothing more about is over after 2 s
  if it hadn't started, or after 5 s without audio if it had. A sentence that
  wasn't cancelled and goes quiet (not started, or no audio) for 30 s is given
  up on.
- A server whose transcripts of two sentences in a row don't match them
  (sentences of five words or more, without digits) isn't reading back. The
  call ends with a reason: close code 4400 on the phone's socket, an `error`
  with code `refused` on the Watch's bridge.

Nothing changes for a server that answers by itself.

### Agent mode: a fast model in front of Hermes (plugin 0.49+)

One Hermes turn per utterance is slow to start talking. In agent mode a fast
model of your choosing holds the conversation and hands real work to Hermes
as background jobs, the way GPT-Live, Gemini and Grok calls do. Conduit's
Live > Local mode turns it on; Classic's "Hands-free on your speech server"
keeps one Hermes turn per utterance.

Set the fast model in the profile's config (Conduit's Local settings write
it). Any OpenAI-compatible chat-completions server works, local (llama.cpp,
vLLM, Ollama, LM Studio) or remote. Plain `http://` only reaches private,
Tailscale and LAN addresses, since the key goes with every request.

```yaml
voice:
  local_live:
    front_model:
      base_url: http://10.1.10.52:8080/v1   # /chat/completions is added
      model: qwen3-4b-instruct
      api_key: sk-...                        # optional; or api_key_file
      reasoning_effort: none                 # optional: sent as "reasoning_effort"
      headers:                               # optional: extra request headers
        x-opencode-session: conduit-local-live
```

`reasoning_effort` goes in the request body as `reasoning_effort` (for a
model that thinks before it answers: `none` asks for no thinking). Conduit's
Local settings set it as Thinking; unset, nothing is sent and the model
decides. `headers` adds headers to every request, for a provider that asks for
one, and is set only here. The plugin's own headers (`Accept`,
`Authorization`, `Content-Type` and `User-Agent:
Hermes-Conduit-Notifier/<version>`) can't be replaced. For example, OpenCode Go
(`base_url: https://opencode.ai/zen/go/v1`) wants an `x-opencode-session`
header and `reasoning_effort: none` for a fast non-thinking reply.

How a call runs:

- On connecting, Conduit sends `{"type": "conduit.agent", "instructions",
  "tools"}` (the call's live-model instructions and its tools: start_job,
  list_jobs, cancel_job and the rest). The plugin answers
  `{"type": "conduit.agent.ready", "tools": n}`.
- Each utterance the speech server asks about goes to the fast model with
  the call's own conversation (the server's history and system prompt are
  not used) and streams back as it arrives. `<think>` blocks are dropped.
  The speech server never sees a tool.
- A tool call goes to Conduit as `{"type": "conduit.tool.call", "call_id",
  "name", "arguments"}`; Conduit runs it and answers `{"type":
  "conduit.tool.result", "call_id", "output", "speak"}`. start_job answers
  as soon as the job runs, in the call's chat with its job card. A call that
  waits more than 30 seconds tells the model it is still running; a result
  that comes after that, with `speak` true, is handed back as
  `conduit.tool.late` and Conduit says it as an update.
- A job's outcome comes back the way Grok Live's does: once the call is
  quiet, Conduit sends it to the speech server as a user item plus
  `response.create`, and the fast model tells you what Hermes found.
- `{"type": "conduit.agent.note", "text"}` adds context the model keeps
  without answering (a message typed in the call's chat).
- The readiness check is still answered by Conduit. With no fast model set,
  or with one that fails before saying or doing anything, the utterance goes
  to Hermes as a turn instead.
- A reply is finished only by `[DONE]` or a finish reason of `stop`,
  `tool_calls` or `function_call`, never by the connection closing. One that breaks off after
  the model said something or ran a tool is a failure, and never goes to
  Hermes, which could do the tool's work again: the model address ends its
  stream with an error (`local_live_reply_failed`, or a 502 for a reply that
  doesn't stream), a read-back server says the finished sentences and drops
  the rest, and the model's conversation marks the reply cut off. A tool
  call cut off mid-arguments never runs (plugin 0.228.2).
- On a read-back speech server (above), which never asks for replies
  itself, the plugin asks the fast model for each transcription on the
  relay, with the same tools, history and fallback (plugin 0.151.0).

An engine that runs its own fast model (Pipecat behind the relay, say) uses
the same tools with the Local Live key:

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/plugins/conduit_push/local-live/v1/tools` | `{in_call, instructions, tools}`: the call's tools, chat-completions shape |
| POST | `/api/plugins/conduit_push/local-live/v1/tools/call` | `{name, arguments}` in, `{output}` out; 409 with no call |

Job outcomes reach such an engine on the relay as a user
`conversation.item.create` plus `response.create`. `GET /local-live/status`
adds `front_model: {configured, available, base_url, model, has_key,
reasoning_effort, reason}`, and the capability is `local-live-agent`.

### Local Live on the Apple Watch (plugin 0.48+)

A Watch call on Local Live uses the same server, key and model address. The
Watch runs the phone's Local Live session through the call grant's audio
bridge (engine `local_live`, capability `watch-local-live`), and this host
relays its audio and events to the speech server. When the server asks the
model address for a reply, the turn goes to the Watch's call, and this host
runs it as a spoken turn in the bot's Bot Chat (plugin 0.250+: found by its
title, as Conduit finds it, and never made here), since a Watch can't run a
Hermes turn. A bot with no Bot Chat yet, or one that can't be resumed, gets a
chat of the call's own ("Watch call", with a short tag after it on the
gateway's listener), as before, and so does a call whose grant was opened
with `fresh_chat` (capability `watch-fresh-chat`). A turn sent while another device's turn runs
in the Bot Chat waits behind it, and the Watch says so. Only the readiness
check's ask goes to the Watch, which answers it with its greeting. A Watch
that rejoins on the same grant sends `resume_session_id` (from
`started.session_id`) and carries on in that chat. The grant's end closes the
call's view of the chat; it stays in Hermes' history.
`GET /watch-audio/status?profile=` reports `engines.local_live`, and a grant
lists `local_live` once Local Live is available for the profile and the
dashboard serves Hermes' chats.

A Watch whose start says `"approvals": true` answers Hermes' approval
requests on its own card (plugin 0.50.1+, capability
`watch-local-live-approvals`). Any other Watch is told to answer in the chat,
as before.

- Host to Watch, as events on the call's stream:
  - `{"type": "conduit.approval", "id", "command", "description", "choices", "pending", "cut"}`
    shows the chat's oldest pending request. Hermes answers its oldest
    first, so requests come one at a time.
  - `conduit.approval.gone` (with its `id`) takes the card away. That happens
    when Hermes withdraws the request (`approval.cancelled`, or a
    `request.cancel` naming it when Hermes asked by server request), the
    turn ends, or Hermes' own approval timeout (`approvals.timeout`) passes.
  - `conduit.approval.done` (`id`, `resolved`) answers the Watch's answer.
- Watch to host: `{"type": "conduit.approval.answer", "id", "choice"}`, where
  `choice` is one the card offered. It goes to Hermes as `approval.respond`.
- `choices` is `["once", "deny"]` only while exactly one request is pending
  and its command is shown whole (up to 2,000 characters). Otherwise it is
  `["deny"]`, because Hermes' queue can drop a request the plugin never
  hears of (one answered in Conduit), so with more pending the card might
  not be Hermes' oldest.
- The call says "Hermes needs your approval. It's on your Watch." once a
  reply, and the turn stays open: what Hermes says after the answer is
  spoken too. While the card waits, the plugin keeps the turn alive (an SSE
  comment on the model address every 20 s), up to Hermes' own timeout. A
  server that asks the model address without streaming can't be kept so,
  and a turn never lasts past 10 minutes.
- One answer at a time: a second tap, or a rejoined Watch's answer, isn't
  taken, and the next card waits, until Hermes has the first.
- The requests are kept by the call's chat, so a Watch that rejoins on the
  same grant is shown the one still pending, even one Hermes asked between
  the two streams.

## Voice call transcripts

Gemini Live, GPT-Live and Grok Live calls never run a Hermes turn, so nothing records
them. These routes let Conduit save a call's transcript as an ordinary session
in this profile's history, written straight into the session store. They never
start the agent or call a model. A resumed call appends to the same session.

| Method | Route | Returns |
| --- | --- | --- |
| POST | `/api/plugins/conduit_push/voice/sessions` with `{call_id, engine, session_id?, chat_id?, ring_id?, side_chat_id?, title?, turns: [{index, role, text, at?}]}` | `{ok, session_id, chat_id?, written, appended, created}` |
| GET | `/api/plugins/conduit_push/voice/chat-calls?chat_id=[&call_id=]` | `{ok, chat_id, calls: [{call_id, engine, turns?: [{role, text, at}]}]}` |
| GET | `/api/plugins/conduit_push/voice/tags` | `{ok, tags: {session_id: {kind, engine?, archived?, parent_id?, parent_title?}}, chat_calls: [{call_id, chat_id, engine?, started_at?, ended_at?}], chat_chains: {chat_id: [session_id]}}` |
| POST | `/api/plugins/conduit_push/voice/tags` with `{session_id, kind: classic or job, parent_id?, parent_title?}` | `{ok, session_id, kind, ...}` |
| POST | `/api/plugins/conduit_push/voice/archive` with `{session_id}` | `{ok, session_id, archived}` |
| GET | `/api/plugins/conduit_push/voice/summary?session_id=` | `{ok, available, text, covers}` |
| POST | `/api/plugins/conduit_push/voice/summary` with `{session_id, text, covers}` | `{ok, session_id, covers}` |

- Saved sessions keep source `desktop` and no model. Hermes uses a session's
  source as the agent platform and restores the stored model on resume, so
  typing into a saved call behaves exactly like any Conduit chat.
- Each turn's `index` counts from 0 within its `call_id` (at most 100,000),
  with no gaps, and a turn is sent only once it's final: it must have text,
  and an index never changes content afterwards. A row is append-only, so
  the host keeps each call's highest written index (for a session's last 500
  calls): indices at or below it are replays of a retried save and are
  reported as `skipped`, and new turns must continue right after it. A gap
  gets 400 instead of being stored out of order or lost. `written` is one
  past that highest index, where the next save starts. One caveat: the
  append and that record are two separate writes, so a failure between them
  can repeat a line on retry (it never loses one).
- A call attached to a chat (started in it, or a Hermes call from it) sends
  `chat_id`, the chat's stored session id, and no `session_id`. Its turns are
  kept with that chat in `state_meta` instead of a session of its own, under
  the same index rules, and the chat's own messages are never touched;
  `session_id` comes back null and `created` false (no session is made).
  `voice/chat-calls` lists them for the chat; turns come only for the one
  call named by `call_id`. `voice/tags` also lists every chat's kept calls
  (`chat_calls`, the latest 300, oldest first, with each call's first and
  last turn's time), so each device files those chats under Voice and draws
  their call cards; a host whose calls predate the list (or whose list is
  unreadable) reads it from the calls themselves. A chat deleted in Desktop
  leaves the list, and its calls are cleared, the next time it's asked for.
  A chat keeps its latest 50 calls of at most 2000 turns each.
  A compression gives a chat a new session id (Hermes'
  `compression.in_place: false`), and a call stays filed under the id it was
  saved to. So `voice/tags` names each call's chat by its newest id, with
  every id such a chat has had under `chat_chains` (first to newest; a device
  may hold the chat by an earlier one), `voice/chat-calls` answers for the calls of every id
  the chat had, and a save that names a later id of a call's chat continues
  that call where it is filed. A branch or a subagent's run is a chat of its
  own (hermes-conduit issue 4015).
  When the call ends it is written to the memory provider under the chat's
  session, but no session-end hooks fire: the chat goes on. A chat that no
  longer exists gets 422, and Conduit then saves the call on its own. Older
  plugins ignore `chat_id` and save a session as before.
- A chat call answered from a Hermes ring (`conduit_call_user`) also sends
  `ring_id`, and the host remembers the call was placed by Hermes. Each save
  of such a call hands its chat what the user said after the last thing the
  call passed to Hermes (a line linking `conduit://session/...`), as a hidden
  queued turn: the call's lines since then, newest kept within 6,000
  characters, and only when a user line in them has words. The chat answers
  `[SILENT]` when nothing needs doing. The host keeps how many of the call's
  turns the chat took, so a hand-off the chat didn't take (it was busy; tried
  again after 10 and 30 seconds) or a save that failed partway goes with the
  call's next save or Conduit's retry. A call has one hand-off on its way at
  a time: a save meanwhile adds its turns to it, so the chat hears every line
  once and none is skipped (one whose sender went quiet for two minutes
  lapses, and the next save starts another). The call's own lines with no
  user words after them wait for the user's next words. Without this, what the user said after
  the last hand-off (or on a voice mode that hands nothing off) never reached
  the chat that placed the call.
- A chat call that ran its requests in a side chat (one started from a long
  chat, notifier issue 1247) also sends `side_chat_id`, the side chat's
  session id, and the host advertises `voice-side-chat-recap`. Each save
  hands the chat the call's lines it hasn't heard, all of them, in the same
  hidden queued turn as a placed call's hand-off, under the same rules (newest
  kept within 6,000 characters, only once a user line has words, `[SILENT]`
  when nothing needs doing). The chat never sent the call's requests, so
  without it the chat would never hear what the call did. A call placed by
  Hermes keeps its own hand-off.
- A resumed call from a long chat (hermes-conduit issue 3916) appends to its
  session and, when the host advertises `voice-resume-side-chat-recap`, sends
  that session's `chat_id` and the new `side_chat_id` alongside `session_id`.
  The host recaps that call's own turns, the ones the new side chat ran, to
  the home under the same rules, and a later save may name a new side chat for
  the same reason (a resumed chat call's recap then names the new one, and
  recaps from that turn on: a call that ran in its chat first was heard
  there). A save that names no home (a reconnect, or an outbox save that
  arrives first) adds its turns to that call's record under the home it
  already names and the side chat the save supplies or the record already
  has, so the recap goes on. A record that finds a gap restarts at that save
  rather than stopping; the skipped turns stay in the row and the host logs
  the skipped range, not its contents. Each resumed call has
  its own record, so a second resume recaps only its turns
  and a replay hands nothing again; a save naming a chat that isn't one, or a
  malformed side chat id, still stores its turns and recaps nothing. The
  records a row leaves are cleared with it.
- A call saved as its own session (one not kept with a chat) is archived
  when its first save lands, with Hermes' auto-archive stamp
  (`auto_archived`), so Hermes Desktop's chat list doesn't fill up with
  calls. Typing into the row reopens it, and Hermes then un-archives it by
  itself, so a call continued as a chat comes back. A resumed call doesn't
  touch the flag, a retried first save finishes an archive its first
  attempt didn't get to (the call's tag records a done one with
  `archived: true`), and an archive the user sets or clears stays. Conduit keeps
  listing these rows with its calls, and Desktop's Archived view and search
  still find them. Hermes builds without the stamp leave the row listed.
- `voice/archive` archives a Classic voice chat (tagged `classic`) the same
  way when the call that started it ends; Conduit sends it. A pinned or
  already archived chat is left as it is (`archived: false`), and any other
  session gets 422. Such a chat may still be open when its call ends, so
  nothing reopens it: the next turn run in a voice chat archived this way
  (a call row, a Classic chat or a voice job's chat) un-archives it from the
  `pre_llm_call` hook, the way Hermes' reopen does.
- A voice job's chat (tagged `job`) is archived the same way once Hermes has
  answered what voice asked there: at the end of the turn, or when Conduit
  tags it after its call ended. Only while every request in it came from
  voice: a job's prompt, the Watch's next request, or words marked
  `(voice) `, as Conduit and the Watch send a job's corrections. A turn
  typed into it brings it back for good, and a pinned, archived, running or
  unanswered one stays as it is. The chat an unattached call took for its
  first request is the call's chat, never tagged a job (on the phone or
  the Watch), and stays listed.
- A create is idempotent per `call_id`: a retried first save whose response
  was lost continues the row it made instead of starting a second one.
- Appends and summaries go only to rows saved as voice calls; any other
  session id gets 422. A gone row's call record and summary are cleared.
- Conduit's labels (voice call, classic voice chat, voice job) and the resume
  summaries live in Hermes' `state_meta` table, which the agent never reads.
- The routes return 501 on a Hermes without a session store, 409 while the
  session is being compacted, and 422 when the session was deleted or compaction
  has closed it (Conduit then saves the call as a new session). Writes are
  capped at 120 a minute and reads at 600 for the whole dashboard (429 past
  that). Writes assume one dashboard process, as Hermes runs it. Each
  request gets 20 seconds; a store call that hangs past that keeps its worker
  busy until Hermes' own SQLite timeout releases it, and may still complete, so
  a 504 doesn't mean the write didn't land (a retried save skips what did). Writes are serialized per profile, so a slow
  store in one profile doesn't hold up another. A 404 only ever means
  the plugin is too old to have the route.

### Call end

A live call runs no Hermes turn, so on its own Hermes never learns that it is
over. Conduit saves a call only once it has ended (hung up, dropped or timed
out), so a save that stores new turns ends that call's session, the same way
Hermes ends a Desktop chat:

1. The `on_session_end` hook fires with `session_id`, `completed: true`,
   `interrupted: false`, `model` (the voice engine, such as `gemini-live`),
   `platform: "desktop"` and `reason: "voice_call_ended"`.
2. The memory provider named by `memory.provider` (Honcho, Mem0, …) gets the
   call: it is started for that session (with the session's title, as Hermes
   does), sees each exchange through `sync_turn`, then `on_session_end` with the
   call's turns, and is shut down. A turn missing either side (a greeting
   before you spoke, a question the call ended on) isn't synced, as in Hermes.
   A provider that opts in with `voice_archive_protocol = "conduit.voice-archive.v1"`,
   on a Hermes whose `MemoryManager` accepts `initialize_all(voice_archive_protocol=...)`
   and `sync_all(..., messages=...)`, gets the protocol on `initialize_all`, a
   `messages` list of `{role, platform_message_id}` rows per exchange on
   `sync_all` (which Hermes forwards to the provider's `sync_turn(messages=...)`),
   and `platform_message_id` on `on_session_end` rows. The ids are
   `conduit-voice:<call_id>:<turn index>`, so a retried save can be recognized.
   Without that support both sides fall back to the legacy calls: no
   `voice_archive_protocol` kwarg, `sync_all` without `messages`, and
   `on_session_end` rows with only `role` and `content`. A call kept with a chat
   syncs its turns under the chat's session and its receipts the same way, but
   ends nothing there: no `on_session_end` or call-end hooks fire, so the chat
   stays open.
3. The `on_session_finalize` hook fires with `session_id`, `platform` and
   `reason`, through Hermes' own `finalize_session`.

Only the call's new turns go to memory: a resumed call's earlier turns went
there when their own call ended. A retried save that stores nothing new ends
nothing. This runs in the background, one call at a time, so a slow provider
never holds up a save. A step that fails is logged and the rest still run. A
call whose end takes more than two minutes is left to finish on its own while
the next call ends; once three are stuck like that in a profile, that profile's
calls end without these steps until one finishes, and past 20 calls waiting a
call ends without them too (the log says so each time). A call that isn't saved
(saving turned off in Conduit, or no speech from you) ends nothing.

## Dictation words and corrections

Your dictation words and corrections (what speech to text heard, and what it
should write) live in one list per Hermes, in the root Hermes home's
`conduit-dictation-vocabulary.json`, shared by every profile and every Conduit
device. Hermes' own speech to text reads them on every recording through the
`pre_transcription` hook, and the live transcribe-stream socket gets the same
prompt. The lists hold at most 100 words and 100 corrections, each entry at
most 60 characters; blanks and repeats (ignoring case) are dropped.

- `GET /api/plugins/conduit_push/dictation/vocabulary` answers
  `{ok, vocabulary: {words, corrections, updated_at}}`. When this Hermes has an
  install identity it also has top-level `hermes_id` (the same value
  `/capabilities` and saved dashboards use) and `edits: true`, so Conduit
  knows this host accepts per-entry edits without asking for capabilities
  separately; otherwise those fields are absent.
- `PUT /api/plugins/conduit_push/dictation/vocabulary` replaces `words` and/or
  `corrections` (a list left out stays as it was), and
  `POST /api/plugins/conduit_push/dictation/corrections` learns one
  `{heard, written}` pair. These older whole-list routes stay compatible.
- `POST /api/plugins/conduit_push/dictation/vocabulary/edits` applies one
  device's changes without replacing the whole list. Its body has all of
  `hermes_id` (string) and `add_words`, `remove_words`, `set_corrections`
  (`[{heard, written}]`) and `remove_corrections` (arrays; all four are
  required, empty lists allowed). `hermes_id` must match this host's current
  identity; a missing host identity or a different one is refused with 409
  before any change. Malformed bodies and requests that would exceed the
  100-word or 100-correction limit are refused with 400 without changing
  anything (existing entries aren't evicted); the JSON body may be up to
  256 KiB.
  Edits are atomic under the store's lock and matched case-insensitively per
  word and per heard phrase: removals run first, then additions/sets, so a
  later edit for the same word or heard phrase replaces the earlier one and
  replays change nothing. The reply has the same fields as
  `GET /dictation/vocabulary`, always with `hermes_id` and `edits: true`
  (the GET has them only when `hermes_id` is available). Capability `dictation-vocabulary-edits` is advertised only on a
  host whose `hermes_id` is available.

## Voice messages

Conduit sends a voice message Hermes writes out as one upload. The recording
goes into the chat's files, as any attachment does, and Conduit hands it over:

- `POST /api/plugins/conduit_push/voice-messages` with `{id, session_id, path,
  ref, seconds}`: Conduit's own id for the message (asked again with it, the
  message goes once), the chat, the file on this host and its `@file:`
  reference, and the recording's length. `busy` (`queue`, `steer` or
  `interrupt`, the chat's During a response) says what a running reply does with
  it. `turn_surface` is `POST /turn-surface`'s body without its `session_id` and
  `text_sha256`, for the turn's line about where the message was sent from. It
  answers at once with `{ok, id, state: "writing"}`. A recording in a folder of
  keys is refused (400), and so is one outside both the files folder of an
  install that has one (`HERMES_DASHBOARD_FILES_ROOT`) and the profile's
  `attachments/`; Conduit then sends the message itself.
- `GET /api/plugins/conduit_push/voice-messages/{id}` answers `writing`, then
  `sent` with the message's `text`, what Hermes did with it (`status`) and its
  `admission_id`; `failed` when it didn't go, or `unsure` when Hermes couldn't
  say, with an `error`. An outcome is kept for six hours, or until Hermes
  restarts.

Hermes' own speech to text writes the words, with your dictation words and
corrections, and the message goes from the host: the phone may be locked by
then. Two messages in one chat keep their order. A recording Hermes can't make
out, or a host with no speech to text, sends the audio without words. A reply
that is running takes the words alone with Steer or Interrupt, and with Queue
the recording waits its turn. Capability: `voice-messages`.

## Chat takeover

Hermes lets one app own a chat at a time. Hermes Desktop claims a chat on its
first turn and keeps the claim until the chat is closed there, so sending to
the same chat from Conduit is refused with "This chat is open in another Hermes
window/terminal". This route is what Conduit's **Take over** does: it drops the
other app's claim in `runtime/active_sessions.json`, under Hermes' own registry
lock, and Conduit's next send claims the chat.

| Method | Route | Returns |
| --- | --- | --- |
| POST | `/api/plugins/conduit_push/sessions/takeover` with `{session_ids: [..]}` | `{ok, status, surface?}` |

- `status` is `taken_over` (send again), `free` (nobody else holds it),
  `busy` (the other app is running a turn on it, it's a live worker or
  gateway whose turns can't be seen, or the gateway's ledger holds work on
  it; ask again shortly, nothing
  is interrupted; a marker that can't be read counts as running, and only a marker whose writer is provably dead, or a gone owner's marker that names no writer, is ignored) or
  `same_host` (this dashboard process still holds it on a runtime the next
  bullet's release didn't let go: a client on it, for example Conduit on
  another device or the web chat, work running, still building its agent, or
  closing; that claim is left alone).
- A claim this dashboard process holds for a chat runtime no client is
  attached to any more (Conduit's own earlier connection, after its socket
  closed) and that runs nothing (no turn running or marked, no question
  waiting, no delegated work, its agent built, not closing) is let go through Hermes' own release, and the
  route answers `taken_over`: Hermes usually reaps such a runtime or hands its
  claim on by itself, but one it kept refused that device's sends with no way
  out (plugin 0.195.1+). The runtime stays and its next turn claims the chat
  again.
- Hermes' gateway can also hold a chat with no claim at all: work it queued
  in its durable ledger (`session_admissions` and `worker_executions` in the
  profile's state.db), such as another bot's message (message_agent) running
  in a bot's Bot Chat. Hermes refuses every other send to that chat until the
  work ends, so the route answers `busy` without dropping anything, with
  `surface` `bot` for another bot's message and `gateway` for other work.
  Conduit says the bot is answering another bot and sends once it's done
  (plugin 0.77.6+). A ledger that can't be read is skipped (logged as a
  warning) and the claim rules apply.
- The other app writes its turn marker without the registry lock, so a turn
  it starts in the instant between the check and the takeover still loses
  its claim. That turn keeps running there; nothing is interrupted.
- Only Desktop and TUI claims are dropped while their owner is alive: they are
  the surfaces that write turn markers. A live claim from a CLI or kanban
  worker, a gateway, or with no surface answers `busy`, since a running turn there can't be
  seen. A claim whose owner process is gone is dropped whatever its surface,
  as long as no live claim of that kind also holds the chat.
- Only another process's claim is dropped; a claim without a valid pid is
  kept, since it can't be attributed. The other app isn't told: if you
  go back and send from Hermes Desktop, it still believes it owns the chat
  and doesn't see what you sent from Conduit until you reopen the chat there.
- `session_ids` takes 1 to 4 ids of one chat (its stored id and its live id),
  never ids of different chats.
  400 for a bad body, 501 on a Hermes without the ownership registry or turn markers, 503
  when the registry can't be read (ownership is never guessed), 429 past 60
  requests a minute, 504 if the takeover doesn't finish within 20 seconds (ask again: nothing is written after that, short of a write already under way).

The other way round (plugin 0.58.1+): a chat Conduit opened in the dashboard
holds its claim for as long as Conduit stays connected, which used to refuse
the same chat in Hermes Desktop's own process long after Conduit's turn ended.
The dashboard now lets go of Conduit's claim once the chat has been idle for a
minute: no turn running, nothing waiting on an answer, no delegated work, wake-up
or background process still to report, and no turn marker. The chat stays open
in Conduit, and its next send claims it again, or meets the usual refusal and
**Take over** if Desktop took it meanwhile. Only chats whose every client here
is Conduit count; a chat Desktop or the web dashboard also has open in this
process, and Bot Chats, keep their claim.

## A dashboard that relays its chats to the gateway (plugin 0.243.9+)

Since Hermes' 2026-12-03 canary, a standalone `hermes dashboard` with
`dashboard.sessions` unset (or `gateway`) hands every chat socket to its
gateway, starting a sessions-only `gateway run` when none runs, so the chats
and their agents live in that process, not the dashboard's. The plugin's
routes that read or drive a chat are answered there: side
questions (`/side-question`), where a message was sent
(`/turn-surface`, `/turn-surface/discard`), Desktop views (`/sessions/desktop-views`),
takeover (`/sessions/takeover`), the Watch (`/watch-tools/grant`,
`/watch-tools/revoke`, `/watch-tools/memory-off`, `/watch-audio/status`, `/watch-audio/prepare`) and
the voice routes (`/voice/…`: a saved call's
hand-off, its tags, archive and summary), which share their writes and their
lock with the Watch's, so they stay in one process.
The dashboard forwards each to the gateway's own listener, which mounts the
same dashboard and plugin, on a one-use ticket from the gateway's control
socket (the grant Hermes Desktop calls a plugin's routes with), after its own
auth has passed. A gateway that can't be reached answers `503` saying so.
`dashboard.sessions: legacy` keeps the chats, and these routes, in the
dashboard.

## Chat history pages (plugin 0.121+)

Conduit opens a chat with Hermes' page of its newest rows. On a slow link most
of that wait is the page's bytes, even when the phone already holds every row
of it. This route reads the same page through Hermes' own route function and
sends each row the phone says it holds as its fingerprint alone, so only new
or changed rows cross the link.

| Method | Route | Returns |
| --- | --- | --- |
| POST | `/api/plugins/conduit_push/sessions/history-page?profile=` | Hermes' `GET /api/sessions/{id}/messages` answer, with `row_digests` and each held row as `{"conduit_known": fingerprint}` |

- The body takes `session_id`, `limit`, `offset`, `order`, `include_compacted`
  and `inline_images` (true or false) as Hermes' route takes them, and `known`: the
  fingerprints the phone holds (at most 500).
- A row's fingerprint is the first 24 hex characters of the SHA-256 of its
  JSON as UTF-8, keys sorted, no spaces (Python's
  `json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`).
  Conduit never computes one: it keeps the fingerprints `row_digests` sent. An edit, an `/undo` or a compaction changes a row, so the
  changed row comes in full: what Conduit puts together is Hermes' page row
  for row.
- Hermes' answers pass through: 404 for a chat it doesn't have, 400 for a bad
  `order`. 501 when this Hermes has no session routes to read; Conduit then
  reads Hermes' route itself, as it does with an older plugin. 504 when
  Hermes takes over 30 seconds, 429 past 120 reads a minute per profile.
  Every answer is `Cache-Control: no-store`.

## Chat usage (plugin 0.177.34+)

Conduit's Context sheet and its chat lists' Usage Details show one chat's
tokens and cost. Hermes keeps them on each session's row in `state.db` but
only sums them over days and models, so this route reads one chat's: its row,
the rows its compressions continued it into, and the subagent runs it
started. A branch is a chat of its own and isn't counted.

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/sessions/usage?session_id=&profile=` | `{session_id, newest_session_id, model, started_at, compressions, subagent_runs, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, reasoning_tokens, api_call_count, tool_call_count, cost_usd, cost_status, last_turn}` |

- `cost_status` follows Hermes' own per row: `actual` (billed), `estimated`
  (Hermes' pricing table), `included` (a plan that doesn't bill per token),
  `partial` (some calls priced, so `cost_usd` is a floor) or `unknown` (no
  call priced: `cost_usd` is null, never 0, though Hermes stores 0).
- `last_turn` is the turn of the chat's newest saved answer, from the reply
  speed store (below), or null when none was kept for it: a turn still
  running, or an older one, never stands in. It has `{tokens_per_s, ttft_s,
  output_tokens, reasoning_tokens, seconds, input_tokens, cache_read_tokens,
  cache_write_tokens, calls}`. `ttft_s` is the wait for the first streamed
  chunk, null when nothing streamed or the turn was kept before the plugin
  noted it. `output_tokens` counts every call, those too short to time or
  with no timing included, while `tokens_per_s` (null when no call could be
  timed) uses only the timed ones, as `/sessions/reply-speeds` does. The
  other counts are 0 both for none and for a turn kept before the plugin
  noted them, so read `input_tokens` and both cache counts at 0 as unknown.
  An older plugin has no `last_turn`.
- 404 when Hermes has no row for the chat, 501 when its sessions table
  predates the cost columns, 504 past 10 seconds, 429 past 120 reads a minute
  per profile. Every answer is `Cache-Control: no-store`.

## Reply speed (plugin 0.204.0+)

With Show reply speed on, Conduit shows how fast each reply was written, in
tokens per second, beside it on the phone and the desktop. The plugin's
`post_api_request` hook adds each model call's output tokens (the provider's
own count) and writing time to its turn in the profile's
`conduit-reply-speeds.db`, the 20,000 most recently ended turns kept. A call is timed from
its first streamed chunk to its end; one with no streamed chunk, or one that
reports reasoning tokens (hidden thinking can come before the first chunk),
from the request, so a speed can read low but never high. Hermes' own
`avg_tps` averages the chat's last ten calls over their whole time, the wait
for the first token included, and isn't used.

With Show provider on, Conduit also names who served the reply when an
aggregator such as OpenRouter picked one ("via DeepInfra"): Hermes passes the
response's serving provider to the same hook, and each turn keeps the
distinct ones in the order they first served it, at most four. A call
without token counts still names its provider, so such a turn comes with
`tokens_per_s` null and its `providers`.

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/sessions/reply-speeds?session_id=&profile=` | `{session_id, replies: [{row_id, tokens_per_s, output_tokens, seconds, ended_at, providers}]}` |

- Each turn is tied to the reply it ended on: the chat's last assistant row
  with words between the turn's first call and its end (or the next turn's
  start), through the chat's compressions. A row belongs to one turn, the
  older one when two windows hold it. `row_id` is null for a turn whose
  reply isn't saved yet.
- 404 when Hermes has no row for the chat, 501 on a Hermes whose sessions
  table predates the cost columns, 504 past 10 seconds, 429 past 120
  reads a minute per profile. Every answer is `Cache-Control: no-store`.

## A chat's Kanban tasks (plugin 0.197.0+)

Conduit shows the Kanban cards a chat handed to the board above its composer,
on the phone and the desktop, so you can tell they're being worked on after
the turn that made them ended. Hermes stamps each card `kanban_create` makes
with the session that made it, and a worker's own cards inherit it. This
route reads every board (archived boards left out) for the cards stamped with
any of the chat's sessions through its compressions, read-only.

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/sessions/kanban-tasks?session_id=&profile=` | `{session_id, supported, tasks: [{id, title, status, assignee, board, board_name, created_at, started_at, completed_at, error}]}` |

- `supported` is false on a Hermes whose cards carry no session: Conduit then
  shows nothing rather than "no tasks". Archived tasks are left out, and
  `error` is the last failure only while the task is blocked.
- 400 without `session_id`, 404 when Hermes has no row for the chat, 504 past
  10 seconds, 429 past 240 reads a minute per profile. Every answer is
  `Cache-Control: no-store`.

## Done chats (plugin 0.183+)

Conduit's Sessions list dims a chat marked done and lists it under the Status
filter's Done, on every iPhone, iPad, Mac and desktop signed in to the
profile. The user marks a chat from its row's menu or swipe; Hermes marks its
own chat with the `conduit_chat_done` tool (`done: false` opens it again) when
the user asks, or when their own instructions or a skill say to mark finished
work done. A mark stays until someone opens the chat again; a new turn
doesn't open it.

A mark keeps every id of the chat it was given (its lineage root, its session
and the sessions it continued through compactions), and any of them finds it.
Marks live in the profile's `conduit-chat-marks.json`, the newest 5,000.

| Method | Route | Body | Returns |
| --- | --- | --- | --- |
| GET | `/api/plugins/conduit_push/chats/done?profile=` | | `{done: [{ids, at, by}]}`, newest first; `by` is `user` or `agent` |
| POST | `/api/plugins/conduit_push/chats/done?profile=` | `{ids: [...], done: true\|false}` | `{mark}`, null once open |

- 400 for a body without the chat's ids or with `done` not a boolean, 429
  past 240 requests a minute per profile. Every answer is
  `Cache-Control: no-store`.

## Read Bot Chats and group chats

A bot or group chat wears an unread dot in Conduit until its chat is opened.
What was read is kept here, so opening it on one iPhone, iPad, Mac or desktop
clears the dot on the others within about a minute. A Bot Chat is read up to a
time on this host's clock, by its bot's profile name; a group chat up to an
event of its log. Marks only move forward, and live in the root Hermes home's
`conduit-bots-read.json`, shared by every profile, the newest 2,000 of each.

| Method | Route | Body | Returns |
| --- | --- | --- | --- |
| GET | `/api/plugins/conduit_push/bots/read` | | `{bots: {profile: epoch seconds}, rooms: {room id: seq}}` |
| POST | `/api/plugins/conduit_push/bots/read` | `{bots: {profile: seconds since it was read}, rooms: {room id: newest seq read}}`, either one alone too | the same, with these folded in |

- 400 for a body it can't read, 403 for one profile's native ticket (the
  marks are the dashboard owner's), 429 past 240 requests a minute. Every
  answer is `Cache-Control: no-store`.

## Chats opened on Desktop (plugin 0.12+)

Conduit's Unread filter can count a chat as read when you have it open in
Hermes Desktop or the web dashboard on the same host. Hermes has no hook for
a client opening a chat, so the plugin wraps the gateway's `session.activate`
and `session.resume` handlers in the dashboard process. Per chat it keeps the
newest open (`opened_at`) and how long that chat then stayed the one its
Desktop connection had selected (`seen_through`), in
`<hermes home>/conduit-desktop-views.json` (at most 2,000 chats). It never
writes Hermes' own read flag, so Desktop's unread dots don't change.

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/sessions/desktop-views?profile=&since=` | `{ok, observing, reason, views: {stored id: {opened_at, seen_through, client, open?}}}` |

- An open counts when it comes over the gateway's WebSocket from a browser
  engine (Desktop's renderer or the web dashboard: a `Mozilla/` User-Agent);
  `client` is `desktop` when it also says `Electron/`, else `browser`.
  Conduit's own socket, the TUI and hosted rooms never count. The
  User-Agent is the client's own claim, so this is best-effort sorting
  among clients that already hold a dashboard login.
- A connection's selection moves with its next open and ends when its socket
  closes (noticed within 5 seconds). `open: true` marks a chat that is
  selected right now; its `seen_through` is the moment of the read. The host
  can't tell whether anyone is looking at the window, and Desktop also
  re-attaches chats after a reconnect.
- `observing` is false, with a `reason`, while the gateway hasn't loaded
  (`gateway-not-in-process`, also what `plugins.isolation: host` reports) or
  when a Hermes update moved those handlers or the socket's headers
  (`gateway-unsupported`). The
  wrapper never fails a call and always returns Hermes' own response.
- `since` returns only chats seen after that time (seconds since the epoch);
  a value that isn't a finite number returns every chat. 429 past 60 reads a
  minute per profile.
- An open is skipped when the gateway can't say which profile its chat
  belongs to, rather than guessed onto the default profile.

## Quiet while you read in Desktop (plugin 0.20+)

A reply that comes back within 2 minutes in a chat Hermes Desktop (or the
web dashboard) has selected on this host sends no "response ready" push:
you most likely watched it arrive there. A longer turn still pushes, since
you have likely walked away, and every other notification stays as it was:
other chats, background jobs, approvals, questions, failed turns and calls.
There is nothing to set up.

- The selection is the one [Chats opened on Desktop](#chats-opened-on-desktop-plugin-012)
  follows: each Desktop connection's selected chat, ended when it switches
  chats or its socket closes. The host can't see whether the window is in
  front, so a short reply in a chat left selected on an unattended Mac stays
  quiet on the phone (Desktop's own notification still shows on the Mac
  when its window is in the background).
- The dashboard publishes the selected stored chat ids, per Hermes home, in
  `<hermes home>/conduit-desktop-selected.json` (private to the user) when
  they change, and renews the file every 30 seconds while anything is
  selected. The turn hooks trust it for 45 seconds, so a stopped dashboard
  stops quieting anything.
- A turn's 2 minutes run from its `pre_llm_call` to its `post_llm_call`. A
  turn with no start time, a file that can't be read, or `plugins.isolation:
  host` (where Desktop views aren't observed) all push as before.

## Quiet while you read in Conduit (plugin 0.60+)

A reply that lands in a chat you have open in Conduit sends no "response
ready" push, on whichever device you have it open: chatting on a Mac or an
iPad no longer buzzes the paired iPhone and the Apple Watch for each answer
you just watched arrive. Conduit knows when it is in front, so a long turn
stays quiet as long as you keep using Conduit; one left running with nobody
touching or typing for 2 minutes pushes, like Desktop's rule. Every other
notification stays as it was: other chats, background jobs, approvals,
questions, failed turns and calls. There is nothing to set up.

- While a turn runs in the open chat, with Conduit's window active and the
  chat not covered by the list, Conduit holds the chat as on screen with
  `PUT /api/plugins/conduit_push/notifications/on-screen?profile=…` and
  `{"device": "mac", "session_ids": ["<runtime id>", "<stored id>"],
  "hold_s": 90}`, renewing it every 30 seconds while the turn runs and
  someone used Conduit in the last 2 minutes, and sending `"hold_s": 0` once
  nobody has. Low Power Mode and Low Data Mode stretch the renewal like
  Conduit's other polls, and the hold stays three renewals long. Nothing is
  sent while no turn runs.
- After the turn ends the last hold runs out on its own, so the reply's own
  hooks still see it. Leaving the chat or the app sends `"hold_s": 0`, and
  the next reply there pushes as before.
- Each device kind (`iphone`, `ipad`, `mac`, `vision`, `watch`, `windows`, `linux`)
  keeps its own file in `<hermes home>/conduit-on-screen/` (private to the user), so one
  device leaving never ends another's hold (two devices of the same kind
  share a file, and the later report wins). A turn longer than 30 minutes
  pushes whatever Conduit says. A hold longer than 10 minutes, a
  file that can't be read, or a turn whose hooks don't share the profile's
  home with the dashboard pushes as before. Capability `chat-on-screen`.

While you're using Conduit for desktop (plugin 0.223+), the phone gets no
reply pushes at all: the computer notifies you itself, so a reply doesn't
buzz both. "Using" means a Conduit window in front that someone typed, clicked
or scrolled in during the last 2 minutes, with the computer's notifications
on in Conduit's Settings. Approvals, questions, failed turns, calls
and your scheduled jobs' runs still reach the phone.

- Conduit for desktop sends
  `PUT /api/plugins/conduit_push/notifications/computer-in-use?profile=…`
  with `{"device": "mac", "hold_s": 90}` (or `windows`, `linux`) to each of
  the host's profiles every 30 seconds while it's in use, and
  `"hold_s": 0` once it isn't. The report runs out on its own after
  `hold_s` (at most 10 minutes), in `<hermes home>/conduit-on-screen/in-use-<device>.json`.
  Capability `computer-in-use`.

## Muted chats (plugin 0.193+)

Mute one chat's notifications from its menu in Conduit (or in Conduit for
desktop): for 15 minutes, an hour, a day or until you unmute it. The plugin
keeps the mute and skips the pushes itself, so it holds on every paired
device, the Apple Watch included. A muted chat sends no reply push, no
failed-turn push and no automatic alert call for a failed turn, and a
background task it started finishes without a push. When Hermes compresses
a long chat into a new session, the mute still covers it; a branch, a reset
or a subagent's run is a chat of its own. Approvals, questions and calls
still notify, because they wait on you, and scheduled jobs keep their
own switch (Cron runs, above).

- `GET /api/plugins/conduit_push/notifications/muted-chats?profile=…` lists
  the muted chats: each one's `session_ids`, `until` (epoch seconds, `null`
  for until unmuted) and `remaining_s`, so the app counts down on its own
  clock.
- `PUT` the same route with `{"session_ids": ["<runtime id>", "<stored id>"],
  "mute_s": 3600}` mutes a chat (up to 16 ids, a timed mute at most a year);
  `"mute_s": null` mutes it until unmuted and `"mute_s": 0` unmutes it. A
  client sends the chat's own ids, never a branch's parent: the plugin adds
  the chat's other sessions through compression, and both answers list them,
  newest included, so any id the client has finds the mute.
- The profile keeps them in `<hermes home>/conduit-muted-chats.json`
  (private to the user, at most 200 chats, ended mutes dropped on the next
  write). A file that can't be read mutes nothing, so a fault only lets a
  push through. Capability `chat-mute`.

## Cleared on every device (relay 0.35+)

The plugin checks each pairing's authenticated `GET /v1/meta` for
`notifications-clear` before sending. If support is missing, or a relay
rolls back and returns `400 invalid_event_type`, the plugin warns once per
pairing per cache window, skips only the push clear, and checks again on
use after five minutes. Upgrade the relay to 0.35 or newer to resume new
push clears. Old clears aren't replayed: they could dismiss a newer alert.
The desktop clear log still works, and the phone can reconcile waiting
questions and approvals on foreground refresh. Completion alerts may remain
until a later read or reply. Ordinary reply pushes do not need this capability.

When you read a chat's notification, or answer a question or approval, on one
device, the others close the one they still show. The plugin records the clear
for Conduit for desktop and sends a content-free `notifications.clear` event to
the relay, which turns it into a silent background push (`aps: {"content-available": 1}`,
no alert or sound) for every paired device. A clear carries only routing: the
kind (`completion` or `waiting`), `session_ids` (up to 16), an optional `chat`
root, `slot` (16 hex), `request_id` (a clarify decision) and `room`. It never
carries a title, body, question, command, call or place name, and is never
sealed or redacted: on an E2E pairing it carries only the same HMAC thread
token a sealed alert carries (`clear.token`, 16 hex), so the relay computes
the same scoped thread id and the phone matches it to the alert. A pairing
without encryption sends no token. Clear pushes ignore notification
preferences (they are cleanup, not alerts).

The relay coalesces repeated clears to one installation and authenticated
gateway with the same `(installation, gateway, kind, request_id, thread)`
within 3,000 ms (or `(installation, gateway, kind, thread)` when a clear names
no `request_id`), answering `{accepted: true, "delivered": true,
"background": true, "coalesced": true}`, and limits clears to 120 an hour per
installation (`notifications-clear:<installation id>`). Clears with the same
`request_id` through two gateways, or with different threads, send separate
pushes and spend separate rate-limit units: a request id is only unique within
one gateway, and a different thread targets a different alert. The phone also
reconciles from its foreground state if APNs throttles a background push. A
parked clarify decision clears itself when it settles: the relay sends that
installation a `waiting` clear with the decision id as `request_id` when the
last question is answered or when the decision is released
(`DELETE /v1/decisions/:id` answering `cancelled`); it keeps the question
alert's session/chat/room routing (or E2E thread token) so its scoped thread
matches the alert, and waiting clears with the same gateway, kind, request_id
and thread coalesce, so the relay's clear and the plugin's own waiting clear
are one background push and one rate-limit unit. Expiry is covered by the
plugin's clear and the phone's reconcile. The push names the authenticated
gateway and its dashboard binding (`gateway_id`, `dashboard_id`), never the
event's own fields.

What emits a clear:

- a new user-visible turn in a main, non-fork chat (`completion`,
  with the chat root if it differs and the hosted room id when there is one);
  automation turns and queued hidden wakes
  emit none, so an unread notification they didn't write stays standing;
- a clarify decision ending by answer, release, withdraw, expiry or refusal
  (`waiting`, with the decision's `request_id`, session id and chat root when
  known);
- an approval answered outside a fork, and not a smart
  verdict (which sent no push) (`waiting`, seeded first by the approval's
  `session_key` with the same chat/room routing as its alert, so plaintext
  and E2E threads match it);
- a client reporting a chat read with the route below.

- `POST /api/plugins/conduit_push/notifications/clear?profile=…` with
  `{session_ids?, chat?, kind?, slot?, request_id?, room?}` records a clear and
  emits it: at least one of `session_ids`, `chat`, `slot`, `request_id` or
  `room` is required (a group-room read can name the room alone); malformed or
  empty bodies answer 400. It returns
  `{"ok": true, "seq": N}`; a fault recording or queueing a clear never fails
  the route (an older relay may refuse the new event type).
- `GET /api/plugins/conduit_push/notifications/clears?after=<seq>&profile=…`
  returns `{"ok": true, "seq": <newest>, "clears": [...]}` oldest first with
  `seq`, `at`, `kind`, `session_ids` and any `chat`, `slot`, `request_id`, `room`;
  without `after` it returns `{"ok": true, "seq": <newest>, "clears": []}`.
- The profile keeps them in `<hermes home>/conduit-notifications-clear.json`
  (private to the user, the newest 200 clears from the last 24 hours; the same
  target recorded again within two seconds coalesces into the first entry).
  A file that can't be read clears nothing, so a fault leaves notifications
  standing. Capability `notifications-clear`.

On the relay, `notifications.clear` is accepted at `POST /v1/events` with
`clear.kind`, `session_ids`, `chat`, `slot`, `request_id`, `room` and optional
`token` bounded as above; a missing identifier or malformed field is 400
`invalid_clear`. A clear too large for one APNs payload (many long session
ids) is split into several bounded background pushes that keep the same thread
and metadata, while coalescing and the hourly limit still treat it as one
clear. Any `e2e` envelope, title, body, decision, call, place or
session_title beside it is ignored.

## Replies kept quiet, for Conduit for desktop (plugin 0.198.1+)

Conduit for desktop shows your computer's own notification when a chat's
turn ends, and it stays quiet for the replies the plugin keeps quiet by its
own rules: a reply that is only `[SILENT]`, a room lead's routing pick, another member's reply in a room set to
push only its lead's, a script's or Kanban worker's turn, or a quiet cron
run. A turn that fails and sends the phone a push notifies there too,
whatever its reply would have been. A muted chat stays quiet there through Muted chats
(above), which the desktop reads too; what only holds a phone's push (a chat
on screen on another device, a source you turned off) doesn't apply.

- `GET /api/plugins/conduit_push/notifications/quiet-turns?session_id=…&profile=…`
  (up to 16 `session_id`s, a chat's own ids) answers `{"turn": {"session_id",
  "quiet", "age_s"}}`: the newest reply decision among the chat's sessions,
  compressed ones included, or `{"turn": null}` when none is kept.
- The plugin writes each reply's decision as the turn ends, before any
  client hears of it, to `<hermes home>/conduit-quiet-turns.json` (private to
  the user, the newest 200 chats, none older than 10 minutes). A file that
  can't be read answers nothing, so a fault only lets a notification
  through. Capability `quiet-turns`.

## Reply notifications by source (plugin 0.35+)

If you also talk to Hermes in Desktop, a messaging app or the terminal, you
already see those replies there. In Conduit's Settings > Notifications you
choose, per profile, which sources send a "response ready" push: Conduit,
Hermes Desktop and the web dashboard, messaging apps (Telegram, Discord,
Slack, plugin platforms…), and the terminal. Everything is on until you turn
it off. Questions, failed turns, background tasks, cron runs (they have their
own switch) and calls don't follow this. An approval asked in a turn from a
source you turned off waits 45 seconds for your answer there, and notifies only
if it's still unanswered.

- The source is where the message that started the reply's turn was sent,
  not where the chat began: a Telegram chat you continue in Conduit is a
  Conduit reply. Hermes binds each turn to the connection that submitted
  last before it started, so a message queued meanwhile belongs to the
  next turn, not to the reply already running.
- Conduit's socket carries `X-Conduit-Client` (Watch jobs count as Conduit);
  another browser-engine socket is Desktop or the web dashboard. A turn
  with no app connection is placed by its Hermes platform: `cli` is the
  terminal, a Hermes messaging platform is a messaging app. In a chat the
  gateway runs, each message names its client; Hermes' TUI, which may not,
  is known by the reply format it asks for.
- A turn that can't be placed (an app connection run under `plugins.isolation:
  host`, the stdio TUI, a Hermes that moved these) pushes as before.
- The choice lives in the profile's `conduit-notifications.json`.
  `GET /api/plugins/conduit_push/notifications/reply-sources` reads it
  (`{"ok": true, "sources": {"conduit": true, "desktop": false, …}}`) and
  `PUT` with `{"source": "desktop", "notify": false}` changes one.
  Capability `reply-sources`.

## Where in Conduit a message was sent (plugin 0.51+)

Hermes knows a turn came from Conduit, not whether you typed it on an iPad
or said it to CarPlay while driving. Just before Conduit sends a message it
tells the plugin the surface and how the message was entered, and that
message's turn gets one line of context, for example
`[Conduit: this message came from CarPlay in the user's car, spoken. They are likely driving: …]`.
A message typed on an iPhone, iPad, Mac, Vision Pro, Windows PC, Linux PC or Android adds that several
details only the user can give go in one clarify call with open questions,
which Conduit shows as a form they may leave partly blank (0.82+). A spoken
message adds that the answer is heard: Hermes says it in words, not with
`text_to_speech` or a sound file of its own, which a voice would read out as
a file path; a file the user asks for still goes (0.115.1+). A typed message
whose reply Conduit's Read replies aloud setting reads out adds the same
about sound files, since the answer is heard as well as read (0.156.0+).
A message sent from a Mac, Windows PC or Linux PC also starts its turn's
card on the user's iPhone (0.251.0+, see Lock Screen progress).

- `POST /api/plugins/conduit_push/turn-surface` with
  `{"session_id": "<runtime session id>", "text_sha256": "<hex>", "surface": "carplay", "input": "spoken"}`
  answers `{"ok": true, "recorded": true}`. `text_sha256` is the SHA-256 of
  the UTF-8 text Conduit sends in `prompt.submit`. Surfaces: `iphone`,
  `ipad`, `mac`, `windows` (Conduit for desktop on a Windows PC, 0.182.0+;
  capability `turn-surface-windows`; on a Mac it says `mac`), `linux` (Conduit
  for desktop on a Linux PC, 0.210.0+; capability `turn-surface-linux`), `android`
  (Conduit for Android, the community's app; capability `turn-surface-android`),
  `vision`, `watch`, `carplay`, `siri`, and `widget` for a
  widget's button (0.164.12+; an older
  plugin refuses it, and that turn has no line); `input` is `typed` or
  `spoken`, or left out when unknown (a Shortcut, a widget). `"heard": true` on a
  typed message says Conduit will read its reply aloud (0.156.0+; a plugin
  before it ignores the key). Capability `turn-surface`.
- The report is kept on Hermes' in-memory record of that chat (up to 8, for
  15 minutes) and taken by the turn whose message has that hash, when the
  turn came from Conduit's socket. A message that steered or redirected a
  running turn never labels a later one (a goal's next step, a background
  result), and a turn that merges several queued messages, or one Hermes
  rewrote, gets no line. The plugin's own Watch jobs and call chats name
  the Watch themselves.
- On the gateway's own listener (`hermes webapp`, 0.126.0+) there is no such
  record and a turn can't be tied to the socket that sent it, so the plugin
  keeps the report itself, by session id, and the chat's next turn with that
  text takes it, for 15 minutes.
- `POST /api/plugins/conduit_push/turn-surface/discard` with
  `{"session_id": "<runtime session id>", "text_sha256": "<hex>"}` answers
  `{"ok": true, "discarded": true}` (or `false` when none was kept): Conduit
  sends it after a send Hermes refused or that never left the phone, so the
  same words sent from another app in that chat don't take its line. A send
  whose answer was only lost keeps its report, since Hermes may have taken
  it. A discard that arrives before its report (the report was slow) holds
  that text for a minute, and the report is dropped when it lands (0.140.1+).
  Conduit tries a discard that didn't go again after 1, 3 and 9 seconds.
  Capability `turn-surface-discard` (0.126.0+).
- `prompt.submit` refuses keys Hermes doesn't know, so the value can't ride
  there. With the gateway out of this process (`plugins.isolation: host`, a
  compute host) the route answers `"recorded": false`, and a turn on a chat
  that Desktop and Conduit both have open isn't placed as Conduit's
  (reply_sources), so neither gets a line, as before.

## Background review in Helper models (plugin 0.184+)

Hermes runs a background review that decides what goes into memory and
which skills to patch, on `auxiliary.background_review` (`provider`,
`model`, `reasoning_effort`, and `enabled`, which turns the automatic review
off while `/refine` keeps working). It doesn't run after every turn: Hermes
checks two counters after each turn and reviews only when one reaches its
interval, `memory.nudge_interval` (user turns, for memory) or
`skills.creation_nudge_interval` (tool-calling steps, for skills), both 10
by default and 0 for off; Conduit shows both under the switch.

Hermes' dashboard leaves the slot out of its list (NousResearch/hermes-agent#157839), so
`/api/model/auxiliary` didn't show it and `/api/model/set` refused it. The
plugin adds it to that list on the dashboard, after Hermes' own slots, so
Conduit's Models & providers > Helper models and Hermes' Models page show and
set it; Conduit sets `enabled` and the intervals through `/api/config`. A Hermes that lists it
already keeps its own list.

## What a review changed

Hermes' "💾 Self-improvement review" line says only "Memory updated" unless the
profile shows verbose updates, and names no file. While Hermes sums up a review
(an automatic one or `/refine`), the plugin reads the same tool calls and keeps
what the review added, changed or removed in memory, the user profile and
skills, with the file each change landed in (MEMORY.md or USER.md in the
profile's memory folder, or the skill's file), in the profile's
`conduit-review-changes.json` for a month. Hermes' own line is left as it was;
a review whose line doesn't show (Never show, or nothing changed) keeps nothing.

- `GET /api/plugins/conduit_push/review-changes?session_id=…` (one or more of
  the chat's ids, `profile` optional): `reviews`, newest first, each with `at`
  (seconds), `summary` (Hermes' words after the line's prefix) and `changes`
  (`area` memory, user or skill; `action` added, changed or removed; `name` and
  `file` for a skill; `text` and `before`; `path`, and `folder` for a skill).

## Clearing a Hermes speech setting (plugin 0.195.8+)

Hermes' `PUT /api/config` merges what it's sent over `config.yaml`, so a key a
save leaves out keeps its old value, and Hermes reads its speech providers'
settings with a default only when the key is absent. So a speech field Conduit
says to leave blank for the default (a provider's model, voice, language or
endpoint) couldn't be cleared, and a provider pick couldn't drop a stale
`use_gateway` (hermes-conduit issue 3155).

- `POST /api/plugins/conduit_push/config/unset?profile=<name>` with
  `{"keys": ["tts.openai.voice", "tts.use_gateway"]}` takes those keys out of
  the profile's `config.yaml`, with any section that leaves empty, and answers
  `{ok, removed}`: the keys that were there. With none, the file isn't written.
- Only keys under `stt` and `tts` are taken (400 otherwise), at most 20 at a
  time. A managed Hermes answers 409.
- `GET /capabilities` lists `config-unset`.
- In the dashboard's process it holds the lock Hermes' own config routes
  hold, so a save from the dashboard at the same moment can't put a key back.
  A `?profile=` request Hermes serves in that profile's own plugin host
  (0.22.3+) runs outside that lock; Conduit queues its own saves of a
  profile, so they don't overlap.

## Image and video generation models (plugin 0.198+)

Hermes keeps a profile's image backend in `image_gen.provider` and its model
in `image_gen.model` (video: `video_gen.*`). Most backends read a key of their
own first, `image_gen.<backend>.model`, and xAI's and DeepInfra's image
backends read only theirs, so Hermes' own model pick, which writes
`image_gen.model` alone, didn't reach them. An env var such as
`OPENAI_IMAGE_MODEL` or `XAI_IMAGE_MODEL` beats the config for most backends.

- `GET /api/plugins/conduit_push/media-models/image_gen?profile=<name>` (or
  `video_gen`) answers the active backend's models from Hermes' catalog:
  `{kind, has_models, provider, plugin, models: [{id, display, speed,
  strengths, price}], current, default, override}`. `current` is the model the
  backend reads from the config (its default when none); `override` is
  `{env, model}` when the profile sets the env var that backend takes over
  its config, else null.
- `PUT` the same path with `{"model": "<id>"}` saves a model the backend
  lists to `<section>.model`, and to `<section>.<backend>.model` when the
  backend reads only that key or one is already there. It answers
  `{ok, kind, model, plugin, override}`. No backend with models answers 409,
  a model it doesn't list 400, a managed Hermes 409, and a Hermes without the
  catalog helpers 501 (Conduit then uses Hermes' own routes).
- `current` is catalog-scoped: an id the backend no longer lists reads as its
  default, as most backends fall back to it.
- `GET /capabilities` lists `media-models`. Conduit shows the models on
  Capabilities > Tools > Image Generation (and Video Generation).

## Group router in Helper models (plugin 0.187+)

A group room set to pick who answers automatically (Who answers > Pick who
answers automatically) asks one quick model call who a message is for, on
`auxiliary.group_router` (`provider`, `model`, `reasoning_effort`, `timeout`,
20 s by default). Hermes reads it from the install's default profile for
every such room, whichever bots are in it; other profiles' `group_router`
isn't read.

Hermes' dashboard leaves this slot out of its list too, so the plugin adds it
after Background review. Conduit shows it in the default profile's Helper
models, and Group Settings links to it under Pick who answers automatically.

## Step summaries for Conduit (plugin 0.137.4+)

Conduit's step summaries (Settings > Chat, and a run's Explain these steps)
ask Hermes a side question about the chat. Asked with `prompt.btw`, the
question and its answer went to every client on the chat, so Hermes Desktop
showed them as a `[btw …]` note. The plugin's route asks it the way Hermes'
`/btw` does (`agent.side_question.answer_side_question`: a fork of the live
chat on its warm cache, every tool refused, nothing saved, routed by
`auxiliary.side_question` when set) and answers only the device that asked.

- `POST /api/plugins/conduit_push/side-question` with
  `{"session_id": "<runtime session id>", "question": "<text>", "wait_s": 90}`
  answers `{"text": "<answer>"}`. Capability `side-question`.
- A question is at most 40,000 characters and `wait_s` at most 110. Two at a
  time per chat (429), four on the host (503), 30 a minute for the whole
  host. One that outlasts `wait_s` answers 504 and is left to finish.
- The chat must be open on this host (404 otherwise). One whose agent isn't
  loaded is answered by Hermes' one-shot fallback, from the history the host
  still holds, or on the gateway's own listener from the question alone.

## Files in group chats (plugin 0.38+)

A group chat room isn't a session, so Hermes' attach RPCs can't take a file
for it. Conduit uploads photos and files picked in a room's composer with
`POST /api/plugins/conduit_push/room-files` (`{"name": "photo.jpg",
"data_base64": "…"}`, up to 50 MB) and puts the `@file:` reference it gets
back (`{"ok": true, "path": "…", "ref_text": "@file:…"}`) on its own line
above the message, as Hermes Desktop does for a chat. The room's members run
on this host and read the file from there. Uploads go to
`<hermes home>/conduit/room-files/<id>/` and are deleted a month later, or
sooner, oldest first, once they pass 2 GB together (checked hourly). An
upload that would leave under 1 GB free on the host is refused (507).
Capability `room-files`.

Conduit draws a picture sent into a room as the picture, and opens or plays
any other file sent there, as in a chat.
`GET /api/plugins/conduit_push/room-files/data-url?path=…` returns one as
`{"dataUrl": "data:…;base64,…"}`, as Hermes' `/api/fs/read-data-url` does,
which hosted and locked installs refuse outside their files folder. It reads
only files `/room-files` stored (404 otherwise), up to 16 MB (413). A
picture's type comes from its bytes (JPEG, PNG, GIF, WebP, HEIC, AVIF); any
other file's from its name, never a picture type the bytes don't back.
Capabilities `room-file-pictures` (plugin 0.142+, pictures) and
`room-file-reads` (0.143+, any file).

In a room with other people's agents, the one tool an agent may call is
`vision_analyze` on a picture sent into the room, by its room-files path.
Hermes' peer route carries no attachments, so a turn whose messages name
pictures (up to the newest 4) is told their paths and to look at them with
`vision_analyze` before answering about them (plugin 0.167.3+); Conduit
sends at most 16 MB a file into such a room, what reaches the others.

## Group pictures (plugin 0.41+)

Hermes' gateway-hosted group rooms carry no picture, so Conduit keeps a
room's custom picture here. `GET /api/plugins/conduit_push/room-images`
returns each room's revision (`{"ok": true, "revisions": {"<room id>":
"<rev>"}}`), so Conduit fetches only pictures it hasn't cached with
`GET /room-images/<room id>` (`{"rev": "…", "mime": "image/jpeg",
"data_base64": "…"}`). `PUT /room-images/<room id>` with `{"data_base64":
"…"}` sets a JPEG or PNG of up to 512 KB; `DELETE` clears it. Records live in
`<hermes home>/conduit/room-images/` (a small record plus the picture per
room, so listing never reads picture bytes), up to 500 rooms (the
oldest go first). Capability `room-images`.

## Group rooms and memory (plugin 0.62+)

In a gateway-hosted group room, each member's turn runs on its own host in a
hidden session (`source: bot_room`, titled `Group: <room id>`), and the
turn's message is the room's new messages, from several people and bots.
Hermes hands that turn to the profile's external memory provider (Honcho,
Hindsight and the like) with no author, so the provider would file everything
said in the room as the owner's own words. The plugin keeps room sessions
from saving into the provider: the per-turn sync, the session-end extraction
and the provider's part of the summary before a compaction are skipped for
them, also after a compaction moves the session to a new id, and for a helper
agent the room's session delegated to (Hermes runs no memory provider in one
today, so that's in case it ever does). Recall still runs, and `MEMORY.md` and `USER.md` still load, so a member knows its owner
in the room; it just doesn't learn from what others say there. The memory and
skill tools work as before, except in a room with other people's agents (below)
where they're blocked. If Hermes' memory manager lacks one of the
methods the plugin guards, the plugin guards the rest and logs a warning
naming what's missing. If Hermes' session store (`state.db`) can't be read
when the plugin needs it to tell whether a session is a room, the plugin logs
a warning and treats that session as an ordinary chat. A host set to
`conduit_rooms_only` (Room settings for a shared Hermes, below) guards only
the rooms Conduit made.

Hermes' own background memory and skill review (the one that runs every few
turns and may write `MEMORY.md`, `USER.md` or a skill) doesn't run on its own
in a guarded room either (plugin 0.214.0+, hermes-conduit#3515); a review you
ask for there yourself still runs.

## Long group room threads (plugin 0.77.6+)

Hermes plans a gateway-hosted room's next turn from the last 24 messages of
each thread. Before planning, it matches each member reply among them to the
user message the reply answered. Once the oldest of those messages is a reply
whose user message was left out, the match fails on every attempt, so the room
gets no more turns, in that thread or any other, and Hermes logs nothing. The
plugin fills in each left-out user message for that match: its place in the
room log is the seq the reply's turn id starts with (Hermes builds turn ids
from it), so the planner plans the same turns it would with the whole thread.
The plugin's gateway load guards the planner there, and its dashboard routes
guard it in a dashboard that runs as its own process and hosts rooms itself
(with `plugins.isolation: host` the routes load in a plugin host process
instead, so they don't guard that dashboard's rooms). Anything else wrong with
a thread still fails the way Hermes fails it. The plugin logs once, at info
level, the first time it fills a message in, and leaves the planner alone,
saying so at info level, when Hermes' planner has no
`_derive_member_watermarks`.

## Group rooms between turns (plugin 0.84.1+)

Hermes' room driver looks at each gateway-hosted room on a thread of its own,
up to four at once. A change, such as a message or a reply, wakes the driver
and marks every room whose pass is still running, for one more pass once it
ends. Hermes asks for that pass by waking the driver the same way, which marks
the passes still running then. So with two rooms or more, their passes can
keep marking each other, and the driver looks at every room over and over,
using CPU, until Hermes restarts. With the plugin, a pass that ends only wakes
the driver, which then looks at its room again, and any other wake still
marks every room being looked at. The plugin's gateway load guards the driver
there, and its dashboard routes guard it in a dashboard or `hermes serve` that
runs as its own process and hosts rooms itself (with `plugins.isolation: host`
the routes load in a plugin host process instead, so they don't guard that
process's rooms). A Hermes whose room driver has no `wakeup` or
`_run_room_once` logs one line, at info level, and keeps its own behaviour.

## Files a reply names (plugin 0.132+)

A reply often names a file by its name or by a path inside a project. This
route finds the file, so the app can open it through Hermes' own `/api/fs/*`
routes. Files that hold keys or passwords (`.env`, `auth.json`, `.ssh/` and
the like) are never answered. On a hosted or locked install only a file inside
the folder Hermes keeps files in is, and none at all while Hermes can't say
which folder that is (its files policy fails to load).

- `GET /api/plugins/conduit_push/workspace/resolve?path=…&session_id=…`: where a file or folder a
  chat's reply names by its name or a path inside a project (`AppState.swift`,
  `docs/plan.md`, `.agents/skills/my-skill/`) is. Pass each id the chat goes by. It tries the chat's
  working folder, then the top of its git repository (a project chat often
  works in a subfolder), then, for a chat with no folder recorded, the
  profile's `terminal.cwd` on a local terminal (where Hermes' file tools put
  such a chat's relative paths), then the newest full path ending in that name (or, for a
  folder, holding it, as a file written inside it does) that the
  chat's own tool calls, tool output and replies carry (a quoted path is
  read whole, spaces, brackets and apostrophes included, and never in
  pieces; an SSH profile, whose paths aren't checked, leaves such a path
  out), and answers with
  `path` (and `via`: `folder`, `chat`, or `absolute` for a full path
  checked as it is) and `isDirectory`, or `path: null` when none is a file
  or folder on this host that may be opened (secret files and, on a hosted install, files outside
  its folder never are). Hidden sessions the chat came from aren't read. On
  an SSH profile the folder's join, else the newest path, is taken
  unchecked.
  Conduit asks when such a name is tapped
  (capability `workspace-resolve`, plugin 0.132+; folders and `isDirectory`,
  capability `workspace-resolve-folders`, plugin 0.205.5+). On an SSH profile
  its machine is asked whether the path is a folder; if it doesn't answer
  within 15 seconds, a folder is told by its trailing slash.

## Hermes calls you (plugin 0.13+)

In a Live Voice call you can hand Hermes a long job and say "call me when
it's done". Conduit asks this profile right away to watch the job's own
Hermes session, held while the call goes on. The first time a turn of that
session ends after you hang up, the plugin sends a **call request** through
the relay instead of the usual "Response ready" or "Turn failed" push: a
"Hermes wants to talk" notification, named for the bot that calls ("Cortana
wants to talk"), whose Talk button opens Live Voice in the
job's chat, where Hermes opens with how the job went. With relay 0.9+ and a
Conduit build that rings, it arrives as a native incoming call (CallKit)
instead, and the notification is the fallback. With relay 0.10+ and a Watch
app that rings, the Apple Watch rings too, and answering on either stops the
other (see Relay API).

While the call goes on, Conduit renews the hold every minute and releases it
when you hang up. A job that ends during the hold gets its usual push and the
call waits: Conduit tells you in the call (and removes the watch), or, if you
hang up first, tells you itself when it releases the hold. If the phone goes
away mid-call (crash, no signal), the hold runs out and the plugin calls on
its own, so the call never depends on the phone reaching this host after the
call.

Calls are off until you turn them on in Conduit's Settings, under Calls from
Hermes. Settings and watches live per profile in
`<hermes home>/conduit-calls.json` (mode `0600`), shared by the turn-end hooks
and the dashboard routes under one file lock, so they survive restarts:

| Setting | Default | Range |
| --- | --- | --- |
| `enabled` (Hermes can call me) | off | |
| `when_asked` (call when I explicitly ask) | on | |
| `decides` (Hermes decides when to call, 0.14+) | off | |
| `alerts` (approval, question and failure calls, 0.14+) | off | |
| `quiet_at_screen` (alert calls wait while I'm at a screen, 0.122+) | on | |
| `ring_near_expiry` (an approval's call rings shortly before it expires) | off | |
| `min_gap_s` (time between calls) | 120 s | 30–3600 s |
| `per_hour` | 6 | 1–30 |
| `per_day` | 20 | 1–60 |
| `rules` (what's worth a call, 0.16+) | empty | up to 500 characters |

| Method | Route | Body | Returns |
| --- | --- | --- | --- |
| GET | `/api/plugins/conduit_push/calls?profile=` | | `{ok, paired, can_ring, settings, bounds, rules_max, watches}`: `can_ring` (0.186+) is true when an iPhone is paired or Conduit on a computer asked for rings in the last 30 days |
| PUT | `/api/plugins/conduit_push/calls?profile=` | `{settings: {...}}` (any subset) | `{ok, settings}` |
| POST | `/api/plugins/conduit_push/calls/watches?profile=` | `{session_ids: [...], title, hold_s?, ended_within_s?}` | `{ok, status: "watching", id}` or `{ok, status: "ended", outcome}` |
| PUT | `/api/plugins/conduit_push/calls/watches/{id}?profile=` | `{hold_s}` (0 releases) | `{ok, status: "watching"}`, `{ok, status: "ended", outcome}` or `{ok, status: "gone"}` |
| DELETE | `/api/plugins/conduit_push/calls/watches/{id}?profile=` | | `{ok, removed}` |
| PUT | `/api/plugins/conduit_push/calls/presence?profile=` (0.14+) | `{hold_s}` (0 releases) | `{ok, status: "present"}` or `{ok, status: "away"}` |
| POST | `/api/plugins/conduit_push/calls/outcomes?profile=` (0.15+) | `{call_id, session_ids: [...], outcome: "declined" or "missed", kind?, title?, reason?, age_s?}` | `{ok, status: "recorded"}`; a declined report for a still-ringing ring within the answer window also settles that relay ring off the request path (relay 0.35+, capability `ring-computer-settle`) |
| GET | `/api/plugins/conduit_push/calls/rings?after=&profile=` (0.180+) | | `{ok, rings: [{id, kind, title, reason, session_ids, name, heading, body, at, state, changed}], now, paired}`: the calls the iPhone rang in the last two minutes, for Conduit on a computer to ring too (with no iPhone paired, 0.186+, the calls that ring the computer alone, while it keeps asking; `paired` false then tells it to report a miss itself), and those settled since `after` (the `now` of its last answer): `state` is `ringing`, `answered` (a call started on any device), `declined` or `missed`. Polled, so it has a bucket of its own |
| GET | `/api/plugins/conduit_push/calls/waiting?session_id=&profile=` (0.70+) | | `{ok, waiting}`: null, `{kind: "question", questions: [{number, question, choices, multi_select, answered, may_leave_blank}]}` (`may_leave_blank` 0.82+) or `{kind: "approval", description, command, command_cut, answered}` |
| POST | `/api/plugins/conduit_push/calls/waiting/answer?profile=` (0.70+) | `{session_id, answer?, question?, choice?, reason?}` | `{ok, status: "answered", ...}`, `{ok, status: "not_waiting"}`, `{ok, status: "refused", message}`, or for an approval Hermes didn't take (0.70.1+) `{ok, status: "too_late" or "failed" or "unconfirmed", message}` |
| GET | `/api/plugins/conduit_push/waiting?profile=` (0.131+) | | `{ok, waiting: [{id, kind: "approval" or "question", session_ids, title, summary, questions, at, room?, decision?}], gateway_id?, card_answers}`, newest first (`room` 0.150.1+, `decision` 0.177.17+); `gateway_id` (0.177.31+) is the relay gateway the profile pairs through, for sealing a `decision` card's answer; `card_answers` (0.215.0+) says `/waiting/answer` takes a `decision` card's answer |
| POST | `/api/plugins/conduit_push/waiting/answer?profile=` (0.215.0+) | `{request_id, question_id, answer}`: a choice, the choices picked (a list), words, or null to leave it blank | `{ok, status: "answered", remaining: [...]}` (the questions still open), `{ok, status: "already_answered", remaining}` or `{ok, status: "not_waiting"}` |
| POST | `/api/plugins/conduit_push/waiting/approval?profile=` (0.216.0+) | `{session_id, choice: "once" or "deny", command_sha?}`: Approve or Deny from an approval's notification; `once` needs the sha of the command the notification showed | `{ok, status: "answered", choice}` once Hermes took it, or `{ok, status}` with `not_waiting`, `changed` (another command waits now), `refused`, `too_late`, `failed` or `unconfirmed` |

- Every chat Hermes waits on the user in is listed by `/waiting` (0.131+),
  one profile at a time, for Conduit's Needs you list, the counts on its
  profile strip and its banner: the chat's ids and title, an approval's
  description or a batch's first question, and when it began. A wait in a
  group room this Hermes hosts also names the room's id (`room`, 0.150.1+),
  so its row opens the room, where its card is answered. A question's row
  carries its card as the push did (`decision`, 0.177.17+), which a Conduit
  on screen draws in the chat when Hermes drew none there. Never a
  command. A
  wait goes once it's answered anywhere or Hermes gave up on it. A question
  no push went out for (no phone paired, or its push dropped before it was
  sent) is listed too, with no `decision`: only its chat takes the answer. An
  approval is answered on its chat's card, or from its notification through `/waiting/approval` (0.216.0+). A `decision` card is answered
  through the relay on a phone, and on a computer, which no notification
  reaches, one question at a time through `/waiting/answer` (0.215.0+): the
  clarify loop takes the batch once every question has its answer, as it
  takes a call's.
- With alert calls on, what Hermes waits on is kept too (0.70+): a question
  batch's choices, or an approval's description and command (up to 600
  characters). A call answered with no chat open, the Apple Watch's, reads it
  from `/calls/waiting` and sends the user's spoken answer to
  `/calls/waiting/answer` (or `answer_call` on its Watch grant, which
  approves or denies only with `answer_approvals: true`; on Local Live the
  host takes the user's words itself, a plain yes or no for an approval). A question
  takes `answer`, a choice's number or label, "the recommended one", or the
  user's own words, for `question` (its number in the batch; the first
  unanswered by default), and answers the next one with `next`. Every
  question is marked `may_leave_blank` (a form's from 0.82, any from
  0.193.10): "skip", "leave it blank" and the like in the app's languages
  leave it blank, as the card's Skip does, and Hermes reads it as skipped (`answer: "left blank"`,
  `skipped: true`); a choice named whole by the words ("Pass") still picks
  the choice. The clarify
  loop takes the batch once every question has an answer. An approval takes
  `choice` (`once` or `deny`, with `reason` for a deny): the agent's process
  resolves the request with that command, never another one queued beside
  it, and a command too long to read out whole can only be denied. The
  answer waits up to 10 seconds to hear how it fared (0.70.1+), so the call
  never says "approved" when nothing ran: `answered` once Hermes took it,
  `too_late` when no pending request was the one read out (answered on
  its card, or timed out), `failed` when nothing picked it up in time (it's
  taken back, so it can't land later), `unconfirmed` while still being
  passed on. Gone once answered anywhere; a call reads one for 2 hours, and
  the Needs you list for as long as Hermes still waits (up to a day).
- A watch names up to 4 session ids (the job's runtime and stored ids) and a
  title of up to 120 characters. It fires once, on the first turn end of any
  of them: `done` (the turn finished), `failed`, or `stopped` (interrupted).
  A replayed hook finds nothing left, so a job calls at most once. Watches
  expire after 24 hours; a profile holds at most 20 (429 past that).
- `hold_s` (0–600) holds the watch while the call goes on. A job that ends
  during the hold keeps its outcome; releasing the hold (`hold_s: 0`) then
  answers `ended` and consumes the watch, and a hold that runs out calls.
  The waiting runs in the agent process, and every turn end also sweeps for
  overdue calls, so a gateway restart doesn't lose one.
- `ended` from POST means one of the job's sessions ended within the last
  `ended_within_s` seconds (how long ago the job's request went out, on the
  phone's clock, so an earlier turn of the same chat doesn't count; the plugin
  remembers turn ends for 30 minutes while calls are on); Conduit then tells
  you itself.
- 409 when the profile isn't paired with Conduit and no computer asked for rings in the last 30 days, or calls (or "call when I
  ask") are off. 400 for an unknown setting or a value outside its range.
  429 past 30 requests a minute per profile.
- A call held back by your limits, or calls turned off after the watch was
  made, consumes the watch and sends the usual push instead. So does a relay
  that refuses the call request (relays before 0.8 don't know it; 0.8 caps
  call requests per installation a day, `call_limit`: 60 before 0.32.2, 240 since), one that took
  the request but couldn't reach Apple, or one that stays unreachable or keeps
  failing (5xx) after three tries (2 s and 4 s apart, same event id); a cron
  job's worker waits up to 10 seconds for those tries before it exits
  (0.81.2+), so a relay that hangs longer loses both. One
  malformed session id drops the job details from the request, on the host
  and on the relay alike; it still opens the chat.
- **Presence (0.14+):** while you're in a Live Voice call, Conduit holds
  presence (`hold_s` up to 600, renewed during the call, 0 at hang-up).
  Nothing rings meanwhile: a call that would go out sends the usual push.
  An Apple Watch call holds it too (0.158.2+): the host renews 90 seconds
  every 30 while it relays the call's audio (GPT-Live, Grok, Local Live),
  keeps it through a rejoin or a provider's drop, and lets go when the
  Watch hangs up (after a drop too), the call fails on the host, a rejoin
  is refused, or the grant ends. Two Watch calls on one profile share it:
  it goes only when the last one ends (0.158.3+).
- **Declined and missed calls (0.15+):** when you decline a call, or it
  rings out, reaches a phone that was offline or is silenced by Do Not
  Disturb, Conduit reports it here with the call's id, session ids, kind,
  title and reason, and `age_s` (how long ago, on the phone's clock). The
  next turn of one of those sessions gets a one-line note through the
  `pre_llm_call` hook, for example "the user declined the phone call you
  placed 12 minutes ago", and takes it, so Hermes hears it once, even if a
  late retry of the report arrives after. Nothing rings again. A retried
  report keeps the first; a profile keeps at most 20 waiting, each for a
  day. When that call still rings at the relay, a decline also settles the
  ring declined (`by: "computer"`) within the answer window, stopping the
  iPhone and Watch with `settled: "declined"` while never counting it
  answered (relay 0.35+); a miss settles nothing, since the iPhone has
  stopped ringing by then. 409 when the profile isn't paired and no computer asked for rings in the last 30 days, 400 for anything malformed.
- **Call prewarm:** when this profile has a speech server set, a call starts
  warming it before it rings: a background dial opens the server's realtime
  socket, waking a sleeping host and starting its model, then closes once the
  server answers. It dials what the live voice would: the same URL with the
  set `model`, the inline key or the key file's, and never a URL, a key file
  or a cloud metadata address the live voice refuses, through `CONDUIT_PUSH_PROXY`
  when it's set, and it follows no redirect, so the key goes nowhere else. The settings and the key are read in the background, so the call rings at once
  either way, and a prewarm that fails changes nothing; the gateway log says
  how it went. With no speech server set, nothing is dialed.
- **Conduit first (0.36+):** every turn of a main conversation also gets one
  line naming what the phone shares with this profile (calendar and
  reminders, health, location, phone status, contacts) and saying to use
  the Conduit tool before other tools, skills or CLIs for the same data,
  such as gog. Each of those tools' descriptions ends the same way. Hermes
  replays each turn's `pre_llm_call` context on later requests, so the line
  is told once while the chat's replayed context still holds it, and again
  once it doesn't (a compaction, a new session, or what's shared changed);
  what's shared is looked up at most once a minute. Subagents don't get it.
- The call request carries the job's id, outcome, title and session ids so
  Conduit can open the right chat. With end-to-end encryption they are sealed
  like any other content; with `redact on` the title is dropped.
- **Ringing (relay 0.9+):** a phone that registered a PushKit token
  (`voip_token`) gets the call request as a VoIP push on the app's `.voip`
  topic, with no alert, the same routing or sealed envelope, and `sent_at`,
  so it rings as a native call. Like a notification, APNs tries to keep it
  for a phone that's offline (for up to a day; best effort, and only the
  newest one per app), and Conduit shows one that arrives late as a missed
  call rather than ringing. Anything that stops it ringing
  (APNs refusing or unreachable, a call with no chat to open) sends the usual
  "Hermes wants to talk" notification instead, and a PushKit token APNs calls
  gone is forgotten until the phone registers a new one. The
  relay answers `rang: true` when APNs took the VoIP push, with `watch: true`
  when the ring was sent to the Watch too (0.23+); the plugin logs where each call went
  (0.113+). Calls carry a `reason` of up to
  200 characters (dropped with previews off, like the title), and the kinds
  `approval` and `question` besides how a job ended. A call that didn't ring
  says why in `ring_refused` (relay 0.29+): `no_ring_token` when the phone gave
  no PushKit token, else Apple's reason (`BadDeviceToken` for a development
  build's token, which only Apple's sandbox takes). `ring_watch: false` rings
  the phone alone.

### Test call (plugin 0.239+)

Settings > Calls from Hermes' **Try a test call**, in Conduit and Conduit for
desktop, rings the device calls ring now, at once (`POST /calls/test`,
capability `call-test`): no chat, no model, no turn to end. It goes the way
Hermes' calls go (the main pairing, moved off one the relay refused), never
falls back to a push, and answers where it went: `rang` (and which device),
`not_rung` (a notification went instead, with `ring_refused`), `muted`,
`apple_refused`, `refused` (the relay knows none of the profile's iPhones),
`blocked`, `relay_failed`, `computer` (no iPhone; a computer asking for rings
rang) or `nowhere`. The Apple Watch isn't rung. Answered, Conduit says calls
work and hangs up; the call names the chat `conduit-test-call`, which no
chat has. `hermes conduit-push test-call` rings the same way from a terminal
and prints where it went.

### Hermes asks to call (plugin 0.14+)

The plugin gives Hermes a `conduit_call_user` tool (toolset `conduit`) and a
bundled skill, `conduit_push:calling-the-user` (plugin skills aren't listed in
the skill index, so the tool's description points to it). Hermes calls it
with a `reason` (one spoken sentence, up to 200 characters) and
`asked_by_user`:

- The call rings when the asking turn ends, so it opens on the finished
  result: the turn's final reply is in the chat the call opens, and the
  reason is said first. This works from any chat Hermes runs in (typed
  chats in Conduit or Desktop, other platforms, cron jobs), not only Live
  Voice.
- `asked_by_user: true` needs "call when I ask"; `false` needs "Hermes
  decides". Either way the limits apply, presence holds it, and a session
  already watched keeps one watch (it takes the reason). While presence
  holds (0.158.2+), the tool answers `in_call` at once and sets nothing up,
  so Hermes doesn't promise a ring that won't come; a call for later, once
  something finishes, is still set up with `conduit_call_watch`.
- **What's worth a call (0.16+):** with `rules` written (the user's own
  words, such as "only if production is down"), a call Hermes decides on
  first answers `check_rules` with them. It goes only when Hermes calls again
  with `fits_rules: true` in the same chat, within 10 minutes, while the rules
  are unchanged. Calls the user asked for skip the rules, and Hermes can read
  them but not change them. The rules are checked when Hermes confirms the
  call, not when it rings, and they steer Hermes rather than bind it:
  `asked_by_user` is Hermes' own word (0.14+), so a call it marks as asked
  for skips them.
- **Call watches (0.17+):** the rules only filter the calls Hermes makes;
  they don't watch anything. When the user asks to be called if something
  happens ("call me if the homelab is down for more than 10 minutes"),
  Hermes uses `conduit_call_watch` and only describes the watch: `what`,
  `how` a run checks it, `for_minutes` it must last, and optional `hours`
  (HH:MM-HH:MM) and `unless`. The plugin writes the cron job as a
  `cronjob_manage` tool call through Hermes' dispatch, so a host's own
  `pre_tool_call` guards on cron jobs see it and can refuse it (0.249.0,
  notifier#1389): named "Call watch: <what>", checked every
  few minutes (picked from `for_minutes`), with a fixed run prompt. A
  one-time event ("call me when the results are certified") is a watch too,
  set `once` and, for a slow event, checked every few hours through
  `every_minutes`. A call at a time ("call me at 12:46", "call me in 20
  minutes") is a watch with `at`: the plugin works the time out on the
  user's phone's clock, the job runs once, then, and its call is placed as
  that run begins, so it rings when the run ends even if the model never
  reports (only an `unless` can call it off): usually within two minutes of
  the time instead of at the next check. A time outside the `hours` given with
  it is refused, to be asked about. `how` is optional
  there: what to look up first. The moment stays put when the user travels
  afterwards, a sync never rings a finished one again, and one
  that passed without a call (Hermes was off then) is listed as such. A `once` watch stops after its
  call (its job is paused and listed as finished; a sync of a note that
  still describes it leaves it so, and setting it again starts it over), so
  a later run that reads the event as over and then as back can't ring again (0.177.3, from sixgodgit's #775). The tools steer Hermes
  to a call watch (or a place rule with a call) for any call about
  something after the turn, rather than a job that only sends a message,
  since `conduit_call_user` rings only when its own turn ends. The same
  `what` is the same watch, so asking again changes it instead of adding
  another. `sync` takes every watch the What's worth a call note describes
  (Conduit's "Have Hermes watch for this"): it changes and adds watches to
  match and lists the ones the note no longer mentions, which Hermes asks
  about before removing. `hours` are the user's own, in the time zone their
  phone last shared (Hermes' clock when it shares none), and a watch's run is
  told the phone's time when the host's differs, so both follow them when
  they travel (notifier#2083). A new watch or place rule names the toolsets
  scheduled jobs are allowed (`platform_toolsets.cron`) plus Conduit's, since
  Hermes 1.x gives a job that names none only its look-up tools; one set up
  before that and still quiet is fixed by setting it again.
  With calls off, or Call when I ask off, no watch is
  set up (listing and removing still work), since its call could never ring
  (0.249.0).
- **A watch's runs:** each run checks and calls `conduit_watch_report` with
  whether it's happening. The plugin keeps the incident per job in
  `conduit-call-watches.json`, waits out `for_minutes` and the allowed hours,
  calls once per incident with the run's sentence as the reason, and tells
  the run what to reply (`[SILENT]` while there's nothing to send). A
  recurring watch's call refused because Call when I ask is off is told once
  and leaves the incident open, so a run after it's turned back on rings if
  it's still happening (0.249.6). Hermes
  defers plugin tools behind `tool_search`, so a run reaches the report
  through `tool_call` when it isn't listed, and the run prompt shows that
  call whole, both arguments filled in, with the report before the reply
  (0.177.10); a quoted `"false"` counts, and a
  call without `saw` rings with the watch's name instead. A watch whose job
  carries an older run prompt gets the current one on its next run (0.170.4),
  a prompt edited on the job by hand included.
  `conduit_call_user` refuses in such a run. Watches set up by 0.16.x (jobs
  that load the skill and keep their own state) keep running as written, and
  setting one again by name or id moves it onto the report.
- A call the user asked for while calls are off answers `calls_off` with a
  `conduit://settings/calls` link for Hermes' reply, which opens Calls from
  Hermes in Conduit, and tells Hermes not to set up a call watch instead.
- The tool shows whenever a call can ring, calls off included (0.134.9+): the
  profile is paired, or Conduit on a computer asked for rings in the last 30
  days (0.186+),
  so "call me" reaches it and gets that answer; before, it was hidden while
  calls were off and Hermes faked a call with a watch that "fires right
  away". The watch tool's description says it is never a way to call now.
  Subagents can't call; their parent can. `conduit_call_watch` shows while
  a call can ring on a Hermes with scheduled jobs, and
  `conduit_watch_report` while one can (it only works in a watch's run).
  When `conduit` is off for cron in `hermes tools`, each watch's job gets
  its own toolset list (cron's, plus `conduit`) so its runs can report.
- If `hermes tools` lists the `conduit` toolset as off for a platform, turn
  it on there.

### Alert calls (plugin 0.14+)

With `alerts` on, Hermes also calls when it waits on you:

- **Approval:** an approval request still unanswered after a minute rings
  (kind `approval`, the request's description as the reason), beside its
  usual answerable notification. Answering it anywhere first
  (`post_approval_response`) or the turn ending cancels the call.
- **Question:** the same for a clarify question (kind `question`), answered
  through Conduit's card, Desktop or the CLI. Needs the clarify middleware
  (Hermes with `register_middleware`).
- **Failed turn:** a turn that fails calls in place of its "Turn failed"
  push (kind `failed`).

Alert calls count against the same limits. In the call, Conduit can read the
approval out and answer it by voice.

With `ring_near_expiry` on (off by default), an unanswered approval doesn't
ring a minute after it's raised: it rings five minutes before Hermes gives it
up (`approvals.timeout`), and never sooner than it would with the setting off,
so a timeout of six minutes or less changes nothing. A call can't answer an
approval older than two hours, so with a longer timeout it rings 1 h 50 min
after the approval was raised. Questions are unchanged. A notification still
goes at once. If Hermes restarts while the call is waiting, the approval and
its call are both gone.

With `quiet_at_screen` on (the default, 0.122+), a turn the user is following
on a screen doesn't ring after a minute: its message came from Hermes Desktop
or the web dashboard (an app socket with a browser user agent), from a
terminal (`cli`, or Hermes' TUI), or Conduit has its chat on screen on any
device. Its question or approval rings only if it's still unanswered after
10 minutes, or 90 seconds before Hermes would give up on it if that's sooner
(`approvals.timeout`, 3.5 minutes into an approval by default; the clarify
timeout), never sooner than a minute, so a user who walked away still hears
about it in time. A failed turn sends its usual
"Turn failed" push instead of calling. A turn whose source
can't be told calls as before.

## Hermes changes Conduit settings (plugin 0.19+)

Ask Hermes to set Conduit up ("make live calls more relaxed", "use Gemini
Live with my memory") and it can, through the `conduit_settings` tool, within
what Conduit allows:

- **Conduit decides what Hermes sees.** Each Conduit uploads the settings it
  shares (key, plain-language title and meaning, choices, value and tier) and
  the user's **Let Hermes change settings** mode to
  `PUT /api/plugins/conduit_push/conduit-settings` when it connects, comes to
  the foreground, changes a shared setting, or a turn used the tool. Anything
  it doesn't list (keys, wake phrase setup, Calls from Hermes, Watch access,
  the mode itself) is out of Hermes' reach.
- **Hermes only asks.** `get` lists the settings; `change` keeps a request
  with the value Hermes saw and a reason; `cancel` takes back one Conduit
  hasn't picked up. Requests wait in the profile's `conduit-settings.json`
  for a day.
- **Conduit applies or asks.** It checks every request against its own list
  again. With the default mode, **Ask me every time**, each change waits for
  the user's Apply. With **Small changes without asking**, the small tier
  (how calls sound, voices) applies with an Undo and the rest still asks.
  **Off** refuses everything. A setting the user changed after Hermes read it
  keeps the user's value. Conduit reports each outcome (applied, dismissed,
  conflict, refused, undone) on its next sync, and `get` shows it to Hermes.
- Speech providers and their keys, `voice.gpt_live` and models are Hermes
  settings, not Conduit's: the tool tells Hermes to change those in its own
  config.

The tool shows only once a Conduit has synced with the profile. Limits: 20
requested changes per device per hour, 10 per call, 8 devices per profile.

## Conduit preferences synced across devices (plugin 0.54+)

Every iPhone and iPad signed in to a profile shares Conduit's preferences
through this plugin: appearance, voice settings, CarPlay and the other
saved dashboards (label and address only). Conduit turns this on in
**Settings > Sync across devices**.

- **What's kept.** Conduit sends only the preferences it chooses to sync, to
  `PUT /api/plugins/conduit_push/conduit-prefs`, and stores nothing else
  here. Passwords, sign-in sessions, Cloudflare tokens, custom headers and
  per-device consent never leave the device. The values live in the
  profile's `conduit-prefs.json` (private to the host user).
- **Conflicts.** The later change wins, timed by this host's clock when it
  arrives.
- **Moving to another host.** Either open Conduit on the new host and choose
  **Settings > Sync across devices > Copy this device's settings here**, or
  copy the file across from the command line:

  ```bash
  hermes conduit-push prefs export conduit-prefs.json   # on the old host
  hermes conduit-push prefs import conduit-prefs.json   # on the new host
  ```

  `import` merges, with the imported values winning; add `--replace` to drop
  the ones the file doesn't list. Use `hermes -p <profile> conduit-push prefs …`
  for a profile other than the default. `prefs show` lists what's synced.

## Composer drafts and starred chats synced across devices

When **Settings > Sync across devices** is on and the plugin reports the
`chat-sync` capability, every Conduit signed in to a profile shares composer
drafts and starred chats through this plugin:

- **Routes.** `GET /api/plugins/conduit_push/chats/sync` returns the profile's
  snapshot (`{ok, revision, server_time, drafts, stars}`, `Cache-Control:
  no-store`); `POST /api/plugins/conduit_push/chats/sync` takes
  `{installation_id, device?, drafts?, stars?}` and answers the merged
  snapshot. Both take `?profile=` like `conduit-prefs` and need no pairing.
  Each record names the installation that sent it (`by`) and its device's
  name (`by_name`, the request's `device` as one printable line of up to 60
  characters, `Conduit` when it sends none; older records read ``""``).
- **What's kept.** One record per chat id and kind: a draft's words and quoted
  passages (`text`, `quotes` with `author`, `text`, optional `comment`) or a
  cleared tombstone, and a star's `starred` flag. Attachments and workspace
  references stay on the device that added them. Records live in the
  profile's `conduit-chat-sync.json` (private to the host user).
- **Conflicts and limits.** The newest `updated_at` (epoch ms) wins; ties and
  simultaneous uploads break by installation id, and cleared-draft tombstones
  are kept 30 days (a sync that changes nothing still writes the file when it
  dropped expired tombstones). Caps: 200 drafts, 2,000 stars, 50 quotes per
  draft, a 512 KB file and a 600 KB request; a draft too large to fit is
  refused.

## Hermes asks you to confirm (plugin 0.34+)

Before an action you should OK (sending a message for you, buying, deleting),
Hermes can ask on your phone with the `conduit_present` tool:

- **Tool.** `confirm` keeps a prompt (title up to 80 characters, a Markdown
  preview up to 2,000, a button label up to 24, up to 5 `spoken_yes`
  phrases, `ttl_minutes` 30 by default and at most 1,440) and wakes the phone
  with a `phone.changes` push (`present:<id>`). `wait_seconds` (up to 120)
  waits for the answer. `status` returns waiting prompts and answers Hermes
  hasn't seen yet (or one by `id`); `cancel` takes one back. States:
  `waiting`, `confirmed`, `declined`, `edit`, `expired`, `cancelled`. Only
  `confirmed` means go ahead; on `edit` you send the corrected request
  yourself.
- **Conduit answers.** It shows a panel over everything, calls included, and
  you confirm by tap or, in a call, by voice. It reports answers and fetches
  waiting prompts with
  `POST /api/plugins/conduit_push/present/exchange?profile=`:
  `{"installation_id", "device", "app_version", "results": [{"id", "outcome": "confirmed|declined|edit", "edit_text"?, "via": "tap|voice"}]}`
  answers `{"ok": true, "prompts": [{"id", "title", "preview", "action_label", "spoken_yes", "session_id", "created_at", "expires_at"}]}`.
  The first answer wins; answers for unknown or finished prompts are ignored.
- **From the notification.** The prompt's notification, on the iPhone or
  mirrored to the Apple Watch, offers Approve, Reject and Review (with a
  Conduit build that offers it). Its sealed push carries `confirm`: the
  prompt's `id`, `title` and whole preview as `text`. Approve needs
  end-to-end encryption, Show in notifications on Full previews, and a
  preview of at most 600 characters with no picture, file, card or HTML in
  it (code is shown exactly as written), so the notification shows all of
  what it covers; any other sealed one
  offers Reject and Review, and a pairing without encryption offers neither.
  The answer goes to `POST /api/plugins/conduit_push/present/answer?profile=`:
  `{"installation_id", "id", "outcome": "confirmed|declined"}` answers
  `{"ok": true, "status": "answered|not_waiting"}`. Directions are answered on their panel only.
- **From another plugin.** One that keeps a prompt with
  `present_store.PresentStore(home).confirm(...)` and wakes the phone with
  `client.enqueue(events.push_event("phone.changes", identifier="present:<id>", mode="alert", ...))`
  gets the same buttons: `enqueue` adds `confirm` from the kept prompt.

The tool shows only once a Conduit with `present-v1` has exchanged with the
profile; subagents can't use it. Prompts live in the profile's
`conduit-present.json` (answers are kept a week). Limits: 20 prompts an
hour, 20 waiting at once, 60 exchanges a minute per profile.

## Health data from Conduit (plugin 0.23+)

Conduit can share Apple Health data with a Hermes profile so the agent can
answer "how did I sleep?" or "how active was I this week?". It's off until
the user turns it on in Conduit, per category (activity, heart, sleep,
workouts, body, vitals, fitness, mobility, cycle, symptoms, hearing,
nutrition, other; plugin 0.208+ for mobility, cycle and the newer activity
and fitness metrics, 0.213+ for symptoms, hearing, nutrition, other data and
the rest of Apple Health's types), with how far back to start.

- **Straight to this host.** The phone posts to
  `POST /api/plugins/conduit_push/health/ingest` over your dashboard
  connection. Health data never passes through the push relay or any
  Conduit server.
- **Sealed end to end.** Each phone agrees a key with the profile once
  (`POST /health/key`, X25519: only public keys cross the wire, so watching
  that exchange doesn't reveal the key). Every batch is sealed with
  ChaCha20-Poly1305 under an HKDF-SHA256 key from it, on top of any TLS, so
  even a dashboard on plain http in your LAN never carries health data in
  the clear. Like any plain-http service, someone actively tampering with
  the connection while the key is set up could still intercept it: use
  HTTPS or a private tunnel when you can.
- **Who can use these routes.** Anyone signed in to your dashboard, as
  for every other dashboard route; push pairing isn't needed. A signed-in
  client could register a new key under a phone's device id and send data
  in its name (the phone notices on its next sync and sets up a new key),
  so treat dashboard access as access to your health data. A new device key
  for a device id drops what the earlier key sent (the phone sends it all
  again), so a re-key can't be used to read a phone's data back; the same
  device key again keeps it, since only that phone can use it.
- **Refusals.** A request the store refuses answers with its HTTP status
  and `{"detail": "<message>", "code": "<word>"}`. `unknown_key` and
  `bad_seal` (409) mean this host doesn't have the phone's key (the phone
  sets up a new one); `too_many_devices` and `schema` (also 409) don't. The
  location routes answer the same way. Other errors carry only `detail`.
- **Summaries first.** Conduit sends the hourly and daily totals Apple
  Health computes on the phone (iPhone and Watch already merged), a summary
  per night of sleep, sleep stage segments, workouts, the logged days of a
  period, and each logged symptom or other entry Apple Health keeps as an
  event (a test result, a heart notification, a stand hour). Raw readings go
  only for categories where the user turns on detailed readings.
- **Stored here only.** The profile's `conduit-health.sqlite3`, mode `0600`.
  A newer computation of a window replaces the older one; a deleted workout
  or reading stays deleted (its id is kept for 30 days to turn away a late
  re-send). History is kept as long as the phone shares it. `GET
  /health/status` reports the device's key, categories and last sync, never
  values, and the metrics this plugin keeps (so Conduit sends only those); `POST /health/wipe` deletes one device's data and key (or
  everything with `{"all": true}`), and Conduit's "Delete health data on
  this host" calls it. Only the voice read below returns health data.
- **Read-only tool.** `conduit_health` (actions `overview`, `daily`,
  `hourly`, `sleep`, `workouts`, `cycle`, `symptoms`, `records`, `samples`; at
  most 92 days per call) with
  its skill `conduit_push:reading-health-data`. It's listed whether or not a
  phone has synced data yet, and until it has, its answer says where to turn
  the sharing on; subagents can't use it. What it returns goes to your
  agent's model like any tool result, which Conduit tells the user before
  they turn sharing on.
- **Detailed readings.** For `samples`, request one metric and optionally
  narrow the local dates to a time window with `sample_start` and
  `sample_end`. Use whole seconds and a UTC offset or `Z`. A reading's
  start must fall at or after the first time and before the second.
  Each call returns up to 500 readings. If you need more, repeat the same
  query with `next_sample_offset` as `sample_offset`. Start over if a sync
  changes the readings between calls.
- **Other profiles on this host** (plugin 0.194+, capability
  `phone-health-profiles`). With "Share with this host's other profiles"
  on in Conduit's Settings > Health (a batch's `other_profiles: true`, kept
  per device; absent leaves it as it was), every other profile on the same
  host that is paired with the same iPhone (the same relay installation in
  its `conduit-push.json`) reads that device's data with `conduit_health`,
  and its overview names the sharing profile. A profile that a phone syncs
  health to itself always reads its own, and if several profiles share
  with the others the first wins (default, then named ones
  alphabetically). When you move health to another profile, the old one
  stops counting (plugin 0.195.7+): a device that turned every category
  off there, or has since synced into another paired profile's store, is
  no longer that profile's own data, so it reads the shared store too. Voice reads stay with the sharing profile, whose key
  they're sealed with.

Limits: 4 devices per profile, 6,000 items and 3 MiB of data per batch
(about 4 MiB sealed; Conduit sends at most 2 MiB and halves a batch the host
or a proxy in front of it turns away as too large), 120 uploads a minute per
profile.

### Voice reads (plugin 0.25+)

Gemini Live, Grok Live and GPT-Live run at Google, xAI and OpenAI, driven by
Conduit, so they can't call Hermes' tools. When the user lets a voice mode read
their health data in Conduit's Settings > Health (off by default and asked per
mode, naming the voice provider, since that company may not be the one Hermes
uses), Conduit offers the voice model `conduit_health` with Hermes' own
description and parameters (minus `device`: a voice read covers only the
asking phone), and runs each call here. That switch lives in Conduit; the
host's boundary is the seal:

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/voice-tools` | Tools this profile can answer for voice (name, description, parameters, which key seals them); empty until a phone has synced |
| POST | `/api/plugins/conduit_push/voice-tools/call` | One sealed read: `{v: 1, tool, device_id, kid, call_id, nonce, ct}` in, `{v: 1, nonce, ct}` out |

- **Sealed both ways with the device's own health key**, with its own HKDF
  directions (`conduit-health-v1 voice device-to-host` / `host-to-device`)
  and associated data binding the tool, key, device and call id. Dashboard access
  alone opens nothing.
- **Only the asking device's data**, matched by id (never by name), so
  another device or a newly registered key reads nothing.
- **Never across keys.** If the device registers a new key while a read
  runs, the answer is refused with `unknown_key` (409) instead of being
  sealed to the old key. The calendar, phone and location reads, and the
  phone's changes exchange, do the same (plugin 0.51.3+).
- Read actions only (the same handler as `conduit_health`), 60 reads a
  minute per profile. Conduit keeps the log of what each call read.
  Shared vector: `tests/health_vector.json` (`voice`).

Calendar and phone status (plugin 0.29+): once a phone shares them,
`conduit_calendar` (read actions only: overview, calendars, events, free_busy,
next, reminders) and `conduit_phone` (status) join the list with `key:
"phone"`. Their call is the phone feature's sealed exchange with `op:
"voice"` (`{v: 1, device_id, kid, call_id, op: "voice", nonce, ct}`, the
tool's name inside the seal: `{call_id, tool, args, provider}` in, `{call_id,
result}` out), answered for the asking phone only. Conduit asks for this per
voice mode in Settings > Calendar & phone. Adding or deleting an event or
reminder in a call is the phone's own tool, with spoken confirmation (deleting
takes the item's id from these reads), so no write is offered here. With plugin 0.30, `conduit_phone` also offers `alarms` (the alarms and
timers Hermes set) and `conduit_contacts` (`people`) joins the list, each once
a phone shares it; setting an alarm or timer in a call is the phone's own tool
too.

### Signed-in voice reads (plugin 0.194.3+)

Conduit for desktop's live calls are signed in to the dashboard but have no
device key to seal with. So the phone also tells the host, inside each
store's sealed sharing, which voice modes the user lets read that data: the
same per-mode choice its own calls follow, as `voice_readers` (Conduit's mode
ids: `gemini-live`, `qwen-live`, `gpt-live`, `grok-live`, `local-live`) in the
location and phone stores' `sharing`, and in a health batch (absent means
unchanged there). A phone that leaves it out lets no signed-in call read
anything. For a signed-in call the host answers only those modes, from the
device that allows them, the last one synced:

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/voice-tools?reader=<mode>` | The tools that mode may use (the same entries as the sealed list) |
| POST | `/api/plugins/conduit_push/voice-tools/read` with `{reader, tool, args}` | `{ok, result}`, the tool's answer; 404 when the user doesn't let that mode read it |
| GET | `/api/plugins/conduit_push/voice-context?reader=<mode>` | `{ok, context}`: lines for the call's start, where the user is (the saved place or area of the latest fix of the last 6 hours, never coordinates, never while paused) and their phone's battery, CarPlay and Focus, as shared; `""` when nothing is allowed or fresh |

Each store is read as its agent tool reads it, through another profile's
store when that one shares with this host's other profiles, and each read, the briefing's
included, is logged as that mode's call: in the store's read log where it
keeps one (location, under `<profile>: <mode> call` when another profile
read it), and in the host's log for every read. A bad `reader` is a 400. The
plugin reports `voice-readers`.

## Location from Conduit (plugin 0.26+)

Conduit can tell a Hermes profile where the user is. It's a building block
rather than one feature: the agent can answer "how far am I from work?",
follow place rules ("call me with my brief when I leave home on weekdays"),
use it from any scheduled job or skill the user teaches it ("check I'm on my
way before each appointment"), and Calls can skip places the user picked.
Two separate opt-ins in Conduit:

- **While talking** (When In Use): one fix when the user sends a message or
  starts a voice call, and again when they've moved over 200 m during a call.
  Precise by default.
- **In the background** (Always): arriving at and leaving saved places
  (up to 20), visits and significant moves. Area by default.

Each layer has its own precision: `places` (saved place names only), `area`
(about 1 km: neighbourhood and town, coordinates rounded to 2 decimals) or
`precise`. The phone applies it before sending and the host applies it again.
Saved places live on the phone: this host gets their names and kinds, never
their coordinates, and each fix carries distances to them instead. A place
marked private is reported only as "at a private place".

- **Straight to this host, sealed.** Same scheme as health with its own key
  and labels (`POST /location/key`, `POST /location/ingest`): X25519, then
  ChaCha20-Poly1305 under an HKDF-SHA256 key. Location never passes through
  the push relay; the relay only carries the on-demand request (below).
- **Stored here only.** The profile's `conduit-location.sqlite3`, mode
  `0600`. History is kept as long as the user picks in Conduit (latest only,
  1, 7 by default, 30 or 365 days). `GET /location/status` reports counts,
  never locations, and `locate.available` (whether `locate` can reach the
  phone: this profile is paired for notifications); `GET /location/reads` lists when the agent read location
  (kept 30 days, without the locations); `POST /location/wipe` deletes one
  device's data and key, or everything with `{"all": true}`. A new device
  key for a device id (a reinstall, sharing turned off and on, a new
  pairing) drops that device's fixes, visits and saved places; the phone
  sends its places again with the new key.
- **Tool.** `conduit_location` (actions `now`, `locate`, `places`,
  `history`, `distance_to`, `rules`, `set_rule`, `remove_rule`) with its
  skill `conduit_push:using-location`. It answers "paused" or "off" when the
  user has paused sharing, logs every read, and subagents can't use it.
- **Voice reads** (plugin 0.28): when the user lets a voice mode read their
  location in Conduit's Settings > Location (off by default, per mode,
  naming the voice provider), `/voice-tools` also offers `conduit_location`
  with only `now`, `places`, `history` and `distance_to` (key `location`),
  sealed as health's voice reads are but with the device's location key
  (`conduit-location-v1 voice device-to-host` / `host-to-device`). It reads
  only the asking device's fix (never its coordinates: area, saved place
  and distances only), places and history, matched by id, and each
  read is logged as "Gemini Live call" (or Grok Live, GPT-Live). Shared
  vector: `tests/location_vector.json` (`voice`).
- **On-demand locate.** `locate` asks the phone for a fresh fix through the
  relay as a silent location push (Apple's Location Push Service Extension),
  which the phone answers only while background sharing is on and not
  paused. At most one every 5 minutes and 30 a day per location store
  (profiles reading a shared one spend its budget).
- **Place rules.** `set_rule` keeps a Hermes cron job named
  `Place rule: <what>` that never runs on its own schedule; an arrive or
  leave event that matches the rule's place (one saved place or any), move
  (arrive, leave or either), days and hours triggers it with a line naming
  the place and move (`GET /location/rules`, `DELETE /location/rules/<id>`).
  The task is anything a cron run can do. A rule fires once a day, or every
  time at least 30 minutes apart (`repeat: "every"`), never for an event
  over 15 minutes old, and never while sharing is paused.
- **Other profiles on this host** (plugin 0.58+). Conduit binds sharing to
  one profile, which keeps the store, key and place rules. With "Share with
  this host's other profiles" on (`sharing.other_profiles: true`), every
  other profile on the same host that is paired with the same iPhone (the
  same relay installation in its `conduit-push.json`) reads that store:
  `now`, `places`, `history`, `distance_to`, `locate` and maps lookups.
  They read only the devices whose own sharing says so (0.194.5+), so an
  iPad that keeps its location to its profile never answers another one,
  nor does its newer fix hide an iPhone that shares out. A
  locate or phone maps lookup goes through the asking profile's own pairing
  and names the sharing profile, so the phone answers it as that profile's.
  Reads are logged in the sharing profile's store as `<profile>: <chat>`.
  `rules`, `set_rule` and `remove_rule` answer `other_profile`: rules stay
  with the sharing profile. A profile that shares location itself (talking
  or background on) always reads its own, and if several profiles share
  with the others the first wins (default, then named ones alphabetically).
  When you move location sharing to another profile, the old one stops
  counting (plugin 0.200.1+), as for health: a device that has since synced
  into another paired profile's store is no longer that profile's own, so
  it and the other profiles read the new store, and only if that one
  shares with the others.
  The fresh-position and maps budgets belong to the sharing profile's
  store, so every profile reading it spends the same ones. Calls placed
  from a reading profile are held back by the shared position, but the
  places to avoid are that profile's own calls settings.
- **No calls at places.** Calls settings `avoid_places` (place ids) and
  `avoid_unknown_place` (also hold calls when there's no recent location,
  or sharing is paused or off): a call that would ring while the user is at an
  avoided place goes out as a notification (status `limited`, reason
  `place`). The latest fix counts for 24 hours with background sharing on,
  otherwise 1 hour.

Limits: 4 devices per profile, 20 places, 256 KiB per batch.

## Maps from the user's iPhone (plugin 0.31+)

`conduit_maps` gives Hermes Apple Maps: `search` (places or categories near
the user, a place or an address), `lookup` (one place or address),
`reverse_geocode`, `directions` (routes with traffic, tolls, steps, by car,
on foot, by transit or bike, and `leave_by` for `arrive_by`; no steps to or
from a saved place, and distances to or from one rounded to 100 m, so its
coordinates stay on the phone) and
`travel_times` (up to 10 destinations at once). Places can be `"me"`, a saved
place's name, an address or a name, `place_id:<id>` from an earlier answer,
or `lat,lon`. It's a building block like location: crons, place rules and
skills can use it.

`navigate` (plugin 0.37+) opens Apple Maps on the iPhone with directions to
a place. It's a confirm prompt (`conduit_present`'s store and exchange)
carrying `maps: {to, mode}`: Conduit opens Maps at once when the user is in
that chat with Conduit open, and otherwise shows a Go button and a
notification, answered by tap or by saying "go" in a call. Conduit says it
can do this with `features: ["maps-navigate"]` in its present exchange;
without one that said so in the last 30 days the tool returns an Apple Maps
link for a text chat. Only a Conduit that says so gets the Go prompt, and
only its answer counts.

The host has no map, so the user's iPhone answers. The tool stores the
lookup sealed for that one phone (location's key, its own HKDF labels) and
wakes it with the same location push as `locate`; the relay sees only a
request id inside the sealed push envelope. Conduit's Location Push
extension fetches the lookup (`GET /location/maps/{id}`), answers it with
MapKit and posts the sealed answer (`POST /location/maps/{id}`). The user's
own position stays on the phone: "from me" answers carry durations,
distances and places at the detail they chose for background sharing
("places only" refuses "me"). It needs background location sharing and a
Conduit that says it answers maps lookups (`sharing.features`); until both are
on, the tool's answer says where to turn that sharing on, and before any
location is shared nothing is logged or stored. Once location is shared,
lookups are logged in the location read log (action and chat, never the
query), a host lookup or a rough guess too; budgets are 30 wakes an hour and 120 a
day, a repeat within 2 minutes is answered from the last answer, and when
the phone doesn't answer, a trip from "me" to a saved place gets a labelled
straight-line guess. Contract: `designs/maps-v1-contract.md` in the project.

Lookups that don't involve the user (or when the phone can't answer) go to
Apple Maps from this host instead, without waking the phone: the relay hands
paired hosts a short-lived Apple Maps Server API token (`POST
/v1/maps/token`; one cached token for every host, so it doesn't identify
one) and the plugin calls `maps-api.apple.com` itself, so the relay never
sees a lookup. Each host uses at most 200 Apple calls a day (a call counts
once the relay has given a token, and a retry after Apple refuses the token
doesn't count again). Saved places
(their coordinates live on the phone) and transit routes need the phone;
"me" on the host is the last shared fix at its detail. A user who turns on
"Keep maps lookups on this iPhone" in Conduit turns the host engine off for
that profile. A relay without a Maps key answers 404 and the host stops
asking for an hour. Self-hosted relays enable it with a key that has "Maps"
enabled for a Maps ID: put it at `deploy/secrets/maps/maps.p8` and set
`MAPS_KEY_ID` in `.env`.

## Asks on the user's computer reach the phone

Hermes' own route to the user's computer ("Execution on this computer": Hermes
Desktop's, and Conduit for desktop's Run on this computer) asks the app there
before a bot's first `device="user"` action, with a card only that app shows.
When that ask is still open after a few seconds, the plugin pushes Input
needed for the chat, naming the computer and what the bot asks to do
("Waiting for your Allow on Agriass-Air: Run a command: ls"), and the chat's
step waits on the user until the computer answers. An ask the computer answers
at once (an agent already allowed, a chat it already allowed) pushes nothing.

## Calendar, Reminders, Focus and phone status from Conduit (plugin 0.27+)

Conduit can share the user's iPhone calendars (every account on the phone),
Reminders, which Focus is on and a snapshot of the phone (battery, charging,
Low Power Mode, CarPlay, audio route, network, motion) with a Hermes profile,
so the agent can answer "what's on today?", find a free slot, add the
dentist on Thursday, remind them to call mum when they get home, or keep it
short when the battery is low. Each kind is off until the user turns it on
in Conduit, with which calendars and lists, how far back and ahead, and
whether notes and attendees are included (off by default).

- **Straight to this host, sealed end to end.** The phone posts to
  `POST /api/plugins/conduit_push/phone/ingest` over your dashboard
  connection, never through the push relay. It agrees its own key with the
  profile (`POST /phone/key`, X25519, separate from health and location, so
  each can be on alone and wiping one never touches another), and every
  body is sealed with ChaCha20-Poly1305 under HKDF-SHA256 keys from it, on
  top of any TLS. The same caveats as health apply: use HTTPS or a private
  tunnel when you can, and treat dashboard access as access to this data.
- **What the user chose, enforced here too.** The phone says what it
  shares in every batch and the store holds it to that: no notes,
  attendees or links without "Include notes and attendees", no attendee
  emails without that switch, no events at all when the calendar is
  "add only" (write-only) or off, and status or Focus forgotten as soon as
  either is turned off. Only the shared window is kept (past days to
  future days); a batch whose events leave out the range stays inside the
  last one shared. `calendars` is the user's current selection, replaced
  whole: events and reminders on a calendar or list it leaves out are
  deleted. Status and Focus are the latest value only. A batch, status or
  Focus time more than 5 minutes ahead of this host's clock is refused
  with code `clock_skew`, so a future-dated batch can't make the real ones
  after it (a sharing change included) look out of date. What a refused
  batch turns off is still forgotten. A calendar or reminders shared
  "read only" (`calendar_read_only` / `reminders_read_only`, plugin
  0.52.0+) are read but never written: every change to them is refused
  with `shared_read_only`, changes already waiting fail at the phone's
  next exchange (as do those whose calendar or list is no longer shared),
  and a refused batch can't lift read-only.
- **Writes are changes the phone applies.** Hermes can't touch the phone's
  calendar, so `conduit_calendar`'s write actions queue a pending change.
  The plugin nudges the phone with a `phone.changes` relay event (sealed
  like any notification when the pairing has end-to-end encryption): a
  visible notification for a change the user approves on the phone
  (`mode: "alert"`), or a silent background push for an add the user lets
  Hermes make without asking (`mode: "background"`); updates, deletes and
  completions always ask, and adds to shared calendars or lists always ask.
  The phone picks the queue up and reports outcomes (applied, edited,
  dismissed, failed, expired) with one sealed `POST /phone/exchange`. The
  notification carries no calendar data beyond the sealed title and body:
  the change itself comes from this host. Pending changes expire after 7
  days, at most 50 per profile. A relay without `phone.changes` refuses
  the nudge; the phone still finds the change on its next exchange.
- **Stored here only.** The profile's `conduit-phone.sqlite3`, mode `0600`.
  `GET /phone/status` reports counts and dates, never content;
  `POST /phone/wipe` deletes one device's data, key and pending changes (or
  everything with `{"all": true}`).
- **Tools.** `conduit_calendar` (reads `overview`, `calendars`, `events`,
  `free_busy`, `next`, `reminders`; writes `add_event`, `update_event`,
  `delete_event`, `add_reminder`, `update_reminder`, `complete_reminder`,
  `delete_reminder` (Conduit builds before it leave that one waiting until
  it expires; deletes and completions carry the item's title and time so
  the phone's card names it);
  `pending` for how changes went, or with `change_id` for one change
  alone; a write with `receipt_only` answers with its own change id and
  status and leaves earlier changes' outcomes unread, for a scheduled job,
  plugin 0.244+) and `conduit_phone` (`status`), with the
  skill `conduit_push:using-calendar`. Each is listed whether or not a phone
  shares what it reads yet, and until it does, its answer says where to turn
  the sharing on; subagents can't use them. Reads say how fresh the copy is
  ("as of" the last sync). What they return goes to your agent's model like
  any tool result, which Conduit tells the user before they turn sharing on.
- **A fresh reading (plugin 0.167+).** `conduit_phone` `status` with
  `fresh: true` wakes the phone with the same silent `phone.changes` push
  an add made without asking sends, and waits up to 15 seconds for it.
  Conduit sends its status on every such wake (an older Conduit only when
  it changed, which the answer reads from the phone checking in). The
  answer's `fresh` says whether a new reading came, the phone's status
  hadn't changed, or it didn't answer in time, and `fresh_result` says the
  same as `new_reading`, `unchanged`, `no_answer`, `not_shared` (the phone
  doesn't share its status) or `not_asked` (not paired, the relay held the
  wake back or couldn't be reached, or a wake less than a minute ago: one a
  minute per profile, since wakes share the relay's hourly allowance; a
  wake that didn't go doesn't count);
  the rest is the usual status. iOS may hold a background wake back, so the tool says so rather
  than guess.
- **Other profiles on this host (plugin 0.194+).** With "Share with this
  host's other profiles" on in Conduit's Settings > Calendar & phone
  (`sharing.other_profiles: true`, capability `phone-health-profiles`),
  every other profile on the same host that is paired with the same iPhone
  (the same relay installation in its `conduit-push.json`) reads that
  device's calendar, reminders, status, alarms, shortcuts and people as
  its own: `conduit_calendar`, `conduit_phone`, `conduit_contacts` and the
  phone line with each message. Its changes queue in the sharing profile's
  store, and the nudge goes through the asking profile's own pairing, so the
  phone picks them up on its next exchange as usual. The two profiles share
  one queue for that device, so `pending` in either lists the other's
  changes too, and only the first to ask sees them as `new`. Devices that
  left the switch off stay out of its reads and changes. A profile that a phone
  syncs to itself always reads its own, and if several profiles share with
  the others the first wins (default, then named ones alphabetically). When
  you move sharing to another profile, the old one stops counting (plugin
  0.195.7+): a device that shares nothing there any more, or has since
  synced into another paired profile's store, is no longer that profile's
  own data, so it reads the shared store too.
  Voice reads stay with the sharing profile, whose key they're sealed with.
- **With each message (plugin 0.167+).** When the user turns on "With each
  message" under Focus and phone status (`sharing.turn_status`, capability
  `phone-turn-status`; only with the status or Focus shared), a turn whose
  message Conduit sent (see [Where in Conduit a message was sent](#where-in-conduit-a-message-was-sent-plugin-051))
  gets a second line after the surface line, for example
  `[Conduit: the user's device "Eric's iPhone" as they sent this: 18% battery, Low Power Mode on, connected to CarPlay, Work Focus on. …]`
  (the device as the user named it, since it may be an iPad).
  It names only what's shared and only readings from the last 30 minutes,
  and says how old they are past two minutes. Turns from other clients,
  rooms with other people's agents and subagents never get it.

- **Alarms and timers (plugin 0.30+).** When the user lets Hermes set them
  (AlarmKit, iOS 26), `conduit_phone` gains `alarms` (the alarms and timers
  Hermes set that are still on: iOS shows an app only its own), `set_alarm`
  (one-off `at`, or `time` HH:MM with `repeats` days), `set_timer`
  (`seconds`) and `cancel_alarm`, as pending changes like calendar writes.
  They ring through Silent and Focus. Setting one goes without asking when
  the user lets Hermes add without asking; cancelling always asks.
- **Contacts (plugin 0.30+).** Only the people the user picks in Conduit:
  name, nickname, a relation the user types ("wife"), phone numbers, emails,
  birthday and organization, read with
  `conduit_contacts` (`people`, with an optional `query`). Turned off, they
  are deleted here. Picking needs no permission; with Contacts access
  (Select Contacts is enough) each sync reads the picked people again, so
  edits made in Contacts arrive, and Conduit flags a person it can't read
  while the host keeps their last copy.
- **A contact's anniversary, or birthday in another calendar.** Shared only
  when the user turns it on for that person in Conduit, and gone from here
  once they turn it off and the phone syncs. `people` then has `dates`:
  `kind` (`birthday` or `anniversary`), `calendar` (Apple's identifier, such
  as `chinese`), `month` and `day` in it, `leap` for a leap month, `year` for
  a Gregorian anniversary that has one, and for another calendar
  `occurrences`, the next days it falls on, worked out on the phone (the host
  converts no calendar). Any other kind of date is refused. Capability
  `phone-contact-dates`.

- **Contact changes (plugin 0.160+).** When the user also lets Hermes change
  contacts, `conduit_contacts` gains `add` (a new contact, who joins the
  picked people), `update` (a picked person's card, by `contact_id`; `phones`
  and `emails` replace the lists whole) and `delete`. Each is a pending change
  the phone always asks about, never added without asking.

- **Shortcuts (plugin 0.159+).** When the user lets Hermes run Shortcuts, they
  list the ones it may run in Conduit, by name, each with what it's for in
  their words. `conduit_phone` gains `shortcuts` (that list) and
  `run_shortcut` (`shortcut` by name, optional `input` text), a pending
  change like an alarm that waits an hour at most. iOS only lets an app start
  a shortcut by opening the Shortcuts app, so the phone runs it when Conduit
  is on screen: the user approves the card (or says yes in a voice call), or
  it runs as soon as they open Conduit when they let Hermes run Shortcuts
  without asking; the notification always alerts. The text the shortcut
  gives back comes with the outcome, as `result` in `pending`.

Limits: 4 devices per profile, 5,000 items and 4 MiB per batch, 50 alarms,
50 Shortcuts and 200 contacts per device, 120 uploads and 60 exchanges a minute per profile,
64 KiB per exchange.

## Apple Watch lookups and jobs (plugin 0.6+, jobs 0.7+, Gemini tokens 0.8+, Qwen tokens 0.75+)

With the wrist down, a Conduit Watch call can't reach Conduit on the iPhone,
but it can reach the push relay over its own internet. For each call Conduit
asks this profile for a grant; the plugin opens it on the relay (see Relay API
above), long-polls the relay for the Watch's sealed calls, runs them here and
seals the answers back. This host opens no inbound route of its own.

| Method | Route | Returns |
| --- | --- | --- |
| POST | `/api/plugins/conduit_push/watch-tools/grant` with `{tools, max_jobs?, job_options?, job_profiles?, carry_jobs_from?, audio?, answer_sessions?, answer_approvals?, memory_scope?, memory_recall?, fresh_chat?}` | `{ok, grant_id, relay_url, key, watch_key, expires_at, tools, max_calls, max_jobs, job_profiles?, jobs_carried_from?, audio?, memory_scope?, fresh_chat?}` |
| POST | `/api/plugins/conduit_push/watch-tools/revoke` with `{grant_id}` | `{ok, revoked}` |
| POST | `/api/plugins/conduit_push/watch-tools/memory-off` with `{memory_scope}` | `{ok, memory_scope, revoked: true}`; this call only, idempotent |

- **Watch memory (`watch-memory-v1`).** After setup, the Watch can fetch
  private facts over its own cellular or Wi-Fi connection without the phone.
  Only on a new authorized call, the phone generates a random lowercase UUID
  `memory_scope` and supplies it with `memory_recall` (boolean; false for
  startup context only). Send both on every renewal of that call. Omit
  legacy `recall_memory` and do not add `watch_memory` to the request's
  tool list. Require both the matching returned scope and `watch_memory`
  in the granted tools. Older plugins ignore these optional fields; a
  missing echo never authorizes standalone memory. `watch_memory` only rides
  a grant that already has other tools: never open a second grant for it,
  which could push out the one holding the call's audio or jobs (a request
  with no other tool is refused with 400). A renewal whose `carry_jobs_from`
  names a grant the host no longer has (expired, dropped, or lost to a
  gateway restart) comes without memory, since nothing proves it is the same
  call; its other tools work, and the Watch doesn't ask the phone instead. Older clients without
  either field retain their existing behavior, not the new revoke protocol.
- The sealed `watch_memory` arguments are `{memory_scope, op}` with `op`
  `context`, `recall`, `check` or `revoke`; only `recall` also takes a
  nonempty `query`. Success echoes `ok: true`, `memory_scope` and `op`,
  with `context` (text) and `recall` (boolean), `results` (text),
  `allowed: true` or `revoked: true`, respectively. Treat failure or an
  unconfirmed check as no permission. Recheck after a lookup and before
  use, including on reconnect. Keep facts out of reusable setup.
- Either device can turn memory off for this call. Apply the local veto
  immediately; retry notifying the host when reachable. A disconnected
  device cannot notify another, and already delivered facts cannot be
  withdrawn. A phone can send `memory-off` even before the grant opens.
  A Watch uses `revoke` on the existing grant. Neither closes audio, changes
  a job slot nor replaces the grant required for a start receipt. Operations
  over the relay still consume the normal grant request budget.
- In each resolved Hermes home `conduit-watch-memory.sqlite3` keeps only
  scope digests and their permission ceiling, never queries, facts or keys.
  It retains those small records across restarts: a delayed grant has no
  trustworthy creation time. Permission can only narrow to context or off;
  enabling requires a new call. Failed storage denies memory on this path
  without stopping other tools. No relay changes are required.

- `tools` names what the call may run: `web_search` and `recall_memory`
  (the same code as the voice lookup routes), and with plugin 0.7
  `start_job`, `list_jobs` and `cancel_job` (granted with the Watch app's
  own `job_news` and `answer_approval`). A grant lasts at most 30
  minutes, holds one profile, and ends when the call does.
- **`answer_call`** (plugin 0.70.0; its approvals confirmed from 0.70.1) answers what Hermes waits on in a call
  from Hermes: granted only with `answer_sessions`, the call's chats, and
  bound to them. It answers a question with the user's words or the number
  of their choice (or "skip" to leave it blank: a form's question from 0.82, any from 0.193.10), and approves or denies only with `answer_approvals: true`
  (the Watch's "Tap or voice" setting), saying it went only once Hermes
  took it. On Local Live the host passes the user's words to it itself.
- **Jobs** start an ordinary Hermes chat on the grant's profile through
  Hermes' own session API in the dashboard process, filed under Voice Jobs in
  Conduit like a job started from the phone; `job_options` carries the
  phone's voice-job model, provider and reasoning effort. `max_jobs` is the
  user's per-call limit (default 5, at most 20, 0 for none), counting the
  jobs that started; three run at once. A grant with jobs allows 120 calls,
  since the Watch also asks for job news (finished jobs and approval
  requests) while they run. Each approval request carries a `fingerprint` of the
  request as shown; `answer_approval` sends it back, and is answered
  `changed` (the new request comes as news) if the request changed since.
  A request Hermes sent without a `request_id` can only be answered with
  the card's `fingerprint`, since Hermes then answers its oldest pending
  request. A start Hermes takes longer than 18 s to accept
  is answered `accepted`, inside the relay's wait, and a start that then
  fails comes as job news. After a start whose acknowledgement never
  reached the Watch, a `list_jobs` call with `{start_rid}` (the original
  sealed call's id) on the same grant answers `{ok, start_rid, status,
  job_id, title}` from the host's in-memory record of a successful start
  (`started` or `accepted`), or `{ok: true, status: "unknown"}` otherwise,
  without starting anything. The record is kept only on that grant, up to
  its `max_calls` entries (a renewal takes over the jobs, not the record: ask
  the grant that carried the start, until it closes); a plain `list_jobs` without `start_rid` is the
  ordinary listing, which an older plugin gives to the lookup too. News whose answer doesn't reach the relay is
  sent again with the next call. A renewal names the call's previous grant
  in `carry_jobs_from`: while that grant is open and on the same profile, its
  jobs move to the new one (`jobs_carried_from`), so a call keeps hearing
  about, listing and cancelling them past a renewal, and the job limit
  counts per call. A renewal that leaves out `max_jobs`, `job_options` or
  `job_profiles` keeps the call's.
- **The call's chat** (plugin 0.78): a `start_job` with `joins_call: true`
  is ordinary work, not asked for in the background, in a separate chat or
  quickly, and not for another profile (the Watch decides, as the phone's
  calls do). The call's first such job runs in the bot's Bot Chat (plugin
  0.250+), or, for a bot with none, makes a chat of the call's own. Each later
  one is still a job of its own, with its own id and news, but runs as that
  chat's next turn, once nothing else runs there (another device's turn in the
  Bot Chat included, waited out for up to 10 minutes), so Hermes keeps the
  earlier requests. A request waiting its turn is answered `accepted` after
  18 s, can be cancelled without touching the running one, and is answered
  `not_started` if the call ends first. The chat closes after its last
  request settles once the call has ended. Without `joins_call`, or from an
  older Watch app, each job gets a chat of its own, as before.
- **A fresh chat** (capability `watch-fresh-chat`): `fresh_chat: true` keeps
  the call out of the bot's Bot Chat. Its ordinary requests, and a Local Live
  call's turns, run in a chat of the call's own on the same profile, so with
  the same tools and memory, and the answer repeats `fresh_chat: true`. An
  older plugin leaves it out and would use the Bot Chat. A renewal that
  leaves it out keeps the call's.
- **Jobs on another profile** (plugin 0.11): `job_profiles` lists the user's
  other profiles (at most 32 names) a call's jobs may run on, as the phone's
  "for Fam, …" jobs do. A `start_job` with `profile` naming one of them runs
  there, on that profile's own model (`job_options` stays with the grant's
  profile) and filed under that profile's Voice Jobs; a name not listed is
  answered `not_started` and never guessed at. A grant with jobs answers
  `job_profiles` (the listed names, possibly none); an older plugin's
  answer leaves it out, and the Watch then sends such jobs through the iPhone.
- **Native tickets** (plugin 0.51.4): a request authorised by a Hermes
  native-http ticket is bound to the ticket's profile home. Its grant opens,
  and its revoke runs, only when the request's profile is that home (else
  403), keeps only
  `job_profiles` on that home (usually none), and carries a previous grant's
  jobs only while every profile they may name, and every job they ran on
  another profile, is on it too; otherwise `jobs_carried_from` is left out and
  the renewal starts with jobs of its own. A ticket whose home the plugin
  can't read is refused (403).
- **Follow-ups** (plugin 0.10): a grant that can start or cancel jobs also
  carries `interrupt_job` (`{job_id, message, kind?}`), as does one that names it. It puts the
  user's words into a job Hermes is still working on, through Hermes'
  `session.redirect` (a steer on a Hermes without it), as Conduit's phone
  calls do. With `kind: "add"` (plugin 0.65.1) the words only add to the
  work, so they go in as a `session.steer` instead, falling back to the
  redirect only when Hermes definitely refuses the steer (or lacks the steer
  method), never on a rejection that might already have delivered the words:
  Hermes keeps the work so far and the job's result still comes as news. The
  answer is `{ok, outcome, title?, error?}`, the outcome being `interrupted`,
  `queued` (taken right after the step Hermes is finishing), `finished`,
  `failed`, `unknown_job` or `unconfirmed` (possibly delivered: its error
  warns not to resend unless the user asks); follow-ups to one job go one at a
  time.
- **Gemini Live tokens** (plugin 0.8): with `live_token` in `tools`, and
  only where this profile has a Gemini key, the Watch can ask for a fresh
  single-use Gemini Live token, minted as `/gemini-live/token` mints one
  and answered with the same fields. It's for a call whose Gemini session
  broke and can't be resumed while the iPhone is out of reach. It travels
  sealed like every answer, so the relay never sees it, and the Gemini key
  never leaves this host. A grant mints at most 6, and a renewal, which only
  the iPhone can ask for, counts its own; a mint that fails, or whose answer
  never reaches the relay, doesn't count. A request for
  `live_token` alone on a profile without a key is refused (503).
- **Qwen Live tokens** (plugin 0.75): `qwen_live_token` does the same for a
  Qwen Live call, minted as `/qwen-live/token` mints one, only where this
  profile has Qwen Live set up. Each tool mints only its own provider's
  credential, and the two share the grant's 6. A request for
  `qwen_live_token` with nothing else grantable on a profile without Qwen
  Live is refused (503).
- **Chats** (plugin 0.18): `find_chat` (`{query}`) and `read_chat`
  (`{number}`) let a call find one of the user's earlier chats on the
  grant's profile and talk about it, as a phone call does. `find_chat` runs
  Hermes' own `GET /api/sessions/search` in process (a query that matches
  nothing as a whole is tried a word at a time) and answers `{count, chats}`,
  the numbered matches as fenced text for the voice model. `read_chat`
  reads only a chat the grant's newest search returned, by its number,
  through Hermes' own `GET /api/sessions/{id}/messages` (newest 500 rows,
  user and Hermes text only) and answers `{chat}` (`{chat: "", title}` for a
  chat with no messages): word for word when
  short, else a summary of the older part (a saved voice call's stored one,
  or one made once per call with Hermes' `compression` model) plus the
  latest turns; `{unknown: true}` for a number the search didn't return. A
  Hermes without the search route leaves both out of the grant, so the
  Watch asks the iPhone instead. Capability `watch-chats`.
- **Approvals** follow the profile's own Hermes approval settings. A command
  that needs one shows on the Watch, which can only approve it once or deny
  it, never for the session or always. Hermes denies it after its own
  approval timeout.
- Jobs need the dashboard to serve Hermes' chats in the same process (not
  `plugins.isolation: host`). Where it doesn't, the grant leaves jobs out and
  the Watch's jobs go through the iPhone. A job still running when its call
  ends keeps running in Hermes, and its chat is closed here once it finishes.
- 400 for a bad body, 409 when this profile isn't paired with Conduit
  notifications, 501 without the `cryptography` package or a relay that
  predates Watch tools, 502/503 when the relay can't open the grant (the call
  then uses the iPhone).

## Apple Watch voice: GPT-Live and Grok (plugin 0.9+)

Gemini Live runs on the Watch itself. GPT-Live on a ChatGPT subscription
speaks only WebRTC, which the Watch can't run, and Grok runs on this host's
xAI sign-in, which never leaves it. So for those two the host holds the
provider session and the Watch streams its audio to it through the push
relay. A Watch grant opened with `audio: true` returns
`audio: {url, version, engines}`. The plugin then dials the relay's gateway
side for that grant and waits, and the Watch dials `url` with the grant's
relay key. The host still opens no inbound route.

| Method | Route | Returns |
| --- | --- | --- |
| GET | `/api/plugins/conduit_push/watch-audio/status` | `{ok, version, engines: {gpt_live: {runtime, source, reason}, grok: {...}}}` |
| POST | `/api/plugins/conduit_push/watch-audio/prepare` | `{ok, version, engines: {gpt_live: {runtime, source, reason}}}` |

- **Messages** are sealed per Watch connection with a key from the grant's
  root, so the relay can neither read nor forge one. The Watch speaks each
  engine's own events, as the phone does, and its tools and jobs go through
  the grant's lookups. The wire format, keys and control messages are
  described where they're built (`dashboard/api/watch_audio.py`).
- **GPT-Live** runs WebRTC in a small helper process
  (`dashboard/watch_audio_helper.py`) under a Python that has `aiortc`. The
  plugin does the SDP exchange with the Codex sign-in itself, so the
  sign-in never enters the helper. On any Hermes install, `prepare` makes the
  plugin's own environment for it: `python -m venv` from the Python Hermes
  runs, or `uv` where that Python has no venv or pip, then
  `pip install --require-hashes -r dashboard/watch_audio_requirements.txt`
  (aiortc 1.15.0 and every package it needs, each pinned with its hashes, so
  nothing can change under the pin; plugin 0.200.3+; about 150 MB), run isolated and without
  Hermes' `PYTHONPATH` so it installs everything aiortc needs rather than
  counting on packages Hermes already has. It goes in
  `~/.hermes/conduit_push/watch-audio-env` (under `HERMES_HOME` when that's
  set, or `CONDUIT_WATCH_AUDIO_ENV`). Nothing is installed into Hermes' own
  Python; if that Python already has `aiortc`, it's used as it is. A host
  whose admin manages packages (no package index, an image built ahead)
  sets `CONDUIT_WATCH_AUDIO_PREPARE=off` (or `0`, `false`, `no`; plugin 0.199.2+): `prepare` then
  runs neither pip nor uv and answers `failed` saying so, and GPT-Live on
  the Watch works only where Hermes' Python (or an environment made before)
  already has `aiortc` and `av`.
  `runtime` reads `ready`, `preparing`, `failed` (with the reason) or
  `missing`, and `engines` in a grant lists `gpt_live` only once it's
  ready. The helper writes to the plugin from its own thread, so a slow
  Watch connection never stalls the WebRTC side: past 2 s of model audio
  waiting, the oldest is dropped, and events are never dropped.
- **Grok** connects to xAI the way the phone's Grok relay does. Grok sends
  a reply's audio faster than it plays, so the plugin paces it to the Watch
  at real time with a little lead, and drops what's left when the user
  speaks over it.
- A host holds at most 4 Watch calls at once, one per grant. 501 when the
  relay predates Watch audio (the grant is closed again) or this Python has
  no `websockets`.
- `probes/watch_audio_client.py` is a command-line stand-in for the Watch:
  it opens a grant with audio, calls through the real relay, plays a WAV
  question and records the answer. `--prepare` makes the GPT-Live runtime
  first.

## Rooms with other people's agents

The routes and commands that linked your Hermes with someone else's for a
shared room are gone. Hermes can still seat an agent from another installation
in a gateway-hosted room by itself (a RoomLink peer member, `target.kind:
"peer"`), and a room linked in an earlier version may still be there. A turn
in such a room keeps one fixed set of rules, on the host of the agent whose
turn it is:

- **No tools.** The one exception is `vision_analyze` on a picture sent into
  the room. Memory and skill writes are refused for the background memory and
  skill review too, since its calls carry the room session's id.
- **Nothing personal.** The agent is told, every room turn, who's asking, that
  it has no tools, and to share nothing personal about its owner. It gets none
  of the plugin's other notes. Its reply leaves the host with
  credential-shaped text (`sk-` API keys, Google and xAI API keys, GitHub and
  Slack tokens, AWS key ids, JWTs, bearer tokens, private key blocks) replaced
  by `[credential removed]`.
- **Not in past-chat search.** `session_search` doesn't find the hidden
  sessions of these rooms, and a direct read of one answers "session_id not
  found".

Choices an earlier version kept (`conduit-rooms.json`) are no longer read, so
none of them opens anything. Rooms of only this host's own agents work as
before, and so does a room whose other agents all live on a Hermes you marked
as your own on this one (`GET` and `PUT /rooms/own-peers`, capability
`room-own-peers`).

The plugin tells a room turn apart by its session: an agent sitting in a room
hosted elsewhere runs in `room_<digest>`, and a local member runs in a hidden
`bot_room` session titled `Group: <room id>` whose room, in the room store
(this profile's `state.db`, the root's, the legacy `shared-state.db` or another
profile's), seats a peer member. A compaction's continuation keeps its room,
and so does a helper agent the room's session delegated to. On a host set to
`conduit_rooms_only` (Room settings for a shared Hermes), a room Conduit
didn't make runs with Hermes' own rules.

If the room's roster can't be read, or isn't in a shape Hermes writes, that
turn gets no tools, with a warning in the log. If the session store itself
can't be read, the plugin can't tell a room's turn from another chat's, so it
blocks each tool call it can't check, in any chat, with a note to the agent to
try again in a moment. These rules work through Hermes' tool hooks, so they
hold only where those run: a profile on the Codex app-server runtime runs
Codex's own tools outside them.

## A member cut off from a room (plugin 0.81+)

When a room's home sends a turn to a member on another installation and that
host refuses it because the room's grant was revoked or has run out, Hermes
records the member's route as needing reauthorization and puts the turn back
in the queue, trying again every 30 s at most, forever, so the room waits on
that member. The plugin fails that member's next queued turn before it's sent,
with the reason "cut off: <member>'s Hermes no longer accepts this room" (a
`turn.failed` in the room's log, with reason code `unknown`: Hermes' failure
codes have none for this), the way Hermes fails a turn whose member has no
destination, so the discussion goes on without them. Hermes marks the route
ready again each time it sets up a retry, so the plugin reads the route before
Hermes sets the turn up. Once its route is ready again, its
turns go through. A member that's only offline is retried as
Hermes retries it, and a turn being stopped or recovered goes to Hermes as
before. A Hermes whose room driver has no `_transport_for` logs one line and
keeps its own behaviour.

## Disbanding a room ends its hidden chats (plugin 0.81+)

Each agent in a gateway-hosted room keeps a hidden session for it (source
`bot_room`, titled `Group: <room id>`), and Hermes keeps those after the room
is disbanded, though Conduit's warning says disbanding ends them. When a room
this host hosts is disbanded (from Conduit, through either room service's
`groups.disband`), the plugin deletes this host's own agents' hidden sessions
for it, in every room, rooms of only your own agents too (Eric, 2026-10-26):
each with its compressed history and its helpers' chats, the way Hermes' own
delete takes one. A branch made from one stays, as a chat of its own. The
disband answers before the delete is done, and never fails because of it. A
session a turn is still finishing in, or one Hermes' delete fails on, is tried
again 30 s later, then a minute after the plugin next loads (Hermes starts, or
reloads the plugin), which also deletes what rooms disbanded before this
version left behind (the newest 512 disbanded rooms of each room store; one
it can't read is logged as a warning and read again at the next load). An
agent placed by `hosted_rooms.profiles` is found in the home that names. A room
whose members the plugin can't read (its store was locked as it was disbanded,
or its roster is damaged) is looked for in every agent's home on this host.
Agents on other people's Hermes keep their sessions for the room: someone who
leaves keeps their agent's session, and a revoke can't tell leaving from
disbanding. A Hermes without `disband_room`, or whose session delete
can't take a compression chain, logs one line and deletes nothing.

### Room settings for a shared Hermes (plugin 0.165+)

Two settings change what the plugin does to Hermes' group rooms, for a Hermes
others use rooms on too. Set them in Hermes' Plugins page (Conduit's
settings), or in the root profile's `config.yaml`; the root's are the ones
read, since a host's rooms are hosted from there, and a change holds from the
next room event, without a restart:

```yaml
plugins:
  entries:
    conduit_push:
      settings:
        cleanup_disbanded_rooms: delete   # or "off"
        conduit_rooms_only: false         # or true
```

- `cleanup_disbanded_rooms`: `delete` (the default) deletes the hidden
  sessions as above. `off` keeps them, as Hermes alone would; the load sweep
  deletes nothing either, and Conduit's Disband warning says the sessions stay (`/capabilities`
  answers `room_chats_kept: true`). `rooms forget` still deletes what you ask
  it to.
- `conduit_rooms_only`: `false` (the default) applies the plugin's room changes
  to every gateway-hosted room on this host. `true` keeps them to rooms Conduit
  made, whose ids start `conduit-`: the memory guard (Group rooms and memory), the
  rules for rooms with other people's agents, and the disband cleanup.
  Another room's turns reach the memory provider and run with Hermes' own
  rules, and its sessions stay when it's disbanded. A room whose id the plugin
  can't read yet is treated as Conduit's. The planner's fill-in, the driver's
  wakeups (Group rooms between turns) and a cut-off member's single failed turn
  stay on for every room: they only keep Hermes' room driver from getting
  stuck.

A value it can't read is the default, with one warning in the log.

Your agent's hidden session for a room hosted elsewhere stays until you
delete it:

```bash
hermes conduit-push rooms forget --room <room id>         # says what it deletes, then asks
hermes conduit-push rooms forget --room <room id> --yes   # without asking
```

It deletes this profile's hidden sessions for that room, with the same delete,
whichever side they're on. If the room is still going on another
Hermes, your agent starts over there in a fresh session on its next turn. A
room hosted here and still going is refused: disbanding it ends its chats.
Conduit does the same through `DELETE /rooms/sessions?room_id=<id>&profile=`,
behind the `room-forget` capability: `{"ok": true, "room_id": ..., "deleted":
1, "kept": 0}`, where `kept` counts sessions a turn is still finishing in (try
again in a minute), with 409 for a room still going here, 503 when Hermes'
session store is busy or won't open, or its delete fails on one (try again
shortly), 501 on a Hermes whose session delete can't take a compression chain
(update Hermes), and 400 for anything that isn't a room id.

## Capabilities (plugin 0.4+)

`GET /api/plugins/conduit_push/capabilities` returns the plugin version and
the Conduit features its routes serve:

```json
{"ok": true, "version": "0.24.1", "loaded_version": "0.24.1", "restart_needed": false, "boot_id": "9f2c41d07a3b5e68", "capabilities": ["gemini-live", "web-search", "...", "pairing", "self-restart"]}
```

Conduit reads it on connect. When a feature it uses is missing, or the route
itself is (a plugin older than 0.4), Settings asks you to run
`hermes plugins update conduit_push` and restart the gateway. Every new route
family adds its name here.

From 0.188, `name` is what Conduit calls this Hermes' saved dashboard when
you haven't named it and its address is an IP address or localhost: the main
bot's name, else the host's name (its first label). It's left out when
neither says more than "Hermes" or a Docker container's id. Conduit and
Conduit for desktop let you rename a dashboard in their Settings.

## Pairing from Conduit (plugin 0.24+)

`POST /api/plugins/conduit_push/pair?profile=` with
`{"pairing_code": "ABCDE-FGHJK", "relay_url": "https://push.milim.dev"}`
makes the same claim as `hermes conduit-push pair` for that profile and saves
the credential in its `conduit-push.json`. `relay_url` is optional (the
profile's current relay, else push.milim.dev) and must be a bare http(s) URL;
the claim carries only the code and the gateway name (the profile's bot's name
when the body names none, else the host's name and the profile), never follows redirects,
and the answer never includes the credential:
`{ok, paired, installation_id, gateway_id, gateway_name, relay_url}`. A
re-pair keeps the profile's redaction choice; it keeps the encryption key when
the same phone and gateway pair again, and otherwise drops it (Conduit
provisions a new one). 400 for a malformed code or URL, 410 when the
code expired or was used, 429 past 10 requests a minute, 502 when the relay
can't be reached.

### Several devices (plugin 0.178+)

A profile can notify every device you use Conduit on: an iPhone, an iPad and
a Mac at once. With `"also": true` (and the device's name as `device_name`),
the claim pairs the asking device besides the ones paired already, instead of
moving the pairing to it. Each device keeps its own credential, gateway and
encryption key. The main device's pairing is `conduit-push.json`, as before,
and each other device's is `conduit-push-devices/<installation id>.json`. Each
is removed on its own. Every notification goes to
each device; a question resolves on the first device that answers, and the
others are released, so a late answer there is refused. Calls, Lock Screen
progress and the phone's tools (calendar, reminders, location) stay with the
main device: the one paired first, or the one picked since. When the relay
answers the main device's pairing 401 (it no longer knows it: that iPhone
registered again, which retires its old installation, or it removed this
host), the main pairing moves to the next device the relay hasn't refused, a
call that was refused goes there at once, and `status` says calls moved; the
refused pairing stays among the others, marked, for Conduit to list. A call
no pairing can take rings Conduit on a computer that's asking for rings, as
with no iPhone paired. Without `also`
(an older Conduit, `hermes conduit-push pair`) the claim moves the main
pairing as before, and the other devices keep theirs.

- `GET /e2e?installation_id=` answers for that device's pairing, with `main`
  and `devices` (each device's `installation_id`, `gateway_id`,
  `device_name`, `paired_at`, `main` and `relay_rejected`, the main one
  first). `POST /e2e` and `POST /e2e/rotate` store the key of the device the
  body names.
- `POST /pair/remove` with `{"installation_id": …}` unpairs that device and
  revokes its credential. Removing the main device makes the device paired
  first after it the main one. A removed device stays removed: Conduit's own
  pairing on connect (`"auto": true`) is refused for it (409) until someone
  pairs it by hand.
- `POST /pair/main` with `{"installation_id": …}` makes that device the main
  one, without pairing again.
- `GET /waiting` names each device's gateway under `gateways`, so a question
  answered from Conduit's Needs you list is sealed for that device's key.
- `hermes conduit-push unpair` unpairs every device; `status` lists them.

## Updating from Conduit (plugin 0.24+)

Conduit updates the plugin with Hermes' own dashboard routes
(`POST /api/dashboard/agent-plugins/install` and
`POST /api/dashboard/agent-plugins/conduit_push/update`), then restarts the
gateway (`POST /api/gateway/restart`), then this dashboard:

- `GET /capabilities` also reports `loaded_version` (the version this
  dashboard process imported), `restart_needed` (the version on disk is
  different) and `boot_id` (new with every dashboard process).
- `GET /capabilities` lists under `degraded` what the plugin can't do on this
  Hermes right now, and leaves the field out when there is nothing (plugin
  0.177.16+). Conduit shows each as a line on the plugin's page in Settings,
  so it isn't only in the host's log. `workspace-files`: Hermes has a managed-files policy and couldn't say which
  folder it keeps files in, so a file named in a chat isn't opened until it can. It clears
  by itself, and a new process starts with none.
- `GET /capabilities` reports `sign_in_ends_on_restart: true` when Hermes'
  password sign-in is on and the dashboard started without a usable
  `dashboard.basic_auth.secret` (or `HERMES_DASHBOARD_BASIC_AUTH_SECRET`), so
  every restart, an update's included, ends every sign-in (plugin 0.193.6+).
  Since 0.218.0 the plugin saves a random secret in `config.yaml` as Hermes
  loads it, the way `hermes dashboard password` does, when the password
  sign-in is set up there with none: the next restart ends sign-ins one last
  time, and the flag isn't reported. It still is, and Conduit says so on its
  sign-in screen, when the secret can't be saved there (a managed or
  unwritable config, or `HERMES_DASHBOARD_BASIC_AUTH_SECRET` set to something
  unusable, since the environment wins). With the flag comes
  `sign_in_ends_on_restart_reason` (plugin 0.219.2+): `env` when
  `HERMES_DASHBOARD_BASIC_AUTH_SECRET` held the unusable secret, so a secret in
  `config.yaml` would do nothing, else `unsaved`. Setting the secret to a long
  random value and restarting Hermes clears it.
- `POST /api/plugins/conduit_push/self/restart` answers
  `{ok, restarting, boot_id, loaded_version, version}` and a second later
  re-executes the dashboard with the command line it started with, keeping its
  pid, so systemd, launchd and terminal launches carry on. When this process is
  also the gateway and it is shutting down (draining), the dashboard waits for
  that shutdown instead of re-executing in the middle of it. On Windows, which
  can't re-execute a process in place, the dashboard exits and a small
  detached helper (`windows_relaunch.py`) starts the same command line again
  once it's gone, in the background, with its output in
  `<HERMES_HOME>/logs/dashboard-restart.log` (from 0.168.9; a dashboard you
  started in a terminal comes back without one). A dashboard a launcher
  script or service already started again is left to run. The restarted
  dashboard is no longer a child of the terminal or Scheduled Task that
  started the first one, so ending that task doesn't stop it, when the task's
  job lets it break away: stop it by its process (Task Manager,
  `Stop-Process`). A job that doesn't allow that keeps the restarted dashboard
  in it, and ending the task stops it as before. A task that runs again later
  finds the port taken and exits. 409 while a chat
  turn this process runs is still going (from Hermes' turn markers); 501
  inside a plugin host and for Hermes Desktop's own backend, where you
  restart Hermes yourself.

The first update to 0.24 still runs the old code, which has no restart route:
restart the dashboard by hand once. The same goes for the first update on
Windows to 0.168.9, the first version that restarts a Windows dashboard.

From 0.63 the host can run the whole update itself, so Conduit can be closed
while it runs:

- `POST /api/plugins/conduit_push/self/update?conduit_profile=<name>` starts it and
  answers `{ok, job}`: Hermes pulls the plugin, the gateway restarts, and the
  dashboard re-executes once no chat turn runs here (a profile the dashboard
  didn't start with comes as `?conduit_profile=`, see above; plain
  `?profile=` still works for the launch profile). When the gateway hosts the
  dashboard in its own process, the dashboard does not re-execute during that
  gateway restart: it lets the shutdown finish, and the gateway's new process
  loads the new plugin and finishes the job. A second call while one
  runs answers the same job. From Hermes 1.0.4 Hermes' pull loads the new
  files into the running dashboard; the job stays with the load that started
  it, and the new load answers for it from there. A host that can't restart itself (a Hermes
  plugin host, Hermes Desktop's dashboard, or one without `sys.orig_argv`)
  still opens the job (0.243.4+): it pulls and points the profiles, skips
  both restarts and ends `done` when the pull brought nothing new, or `failed`
  with `code: "restart_needed"` naming what to restart. Its job says
  `pull_only: true`, and Conduit shows a failed pull's words rather than
  running Hermes' own update, which it can't follow there. A profile whose
  plugin copy is the link to the main install (named after the install's
  folder) pulls the main install, in the main Hermes home, since Hermes
  refuses a link under the profile's `plugins/`; every profile follows it. 501 only when Hermes
  lacks its own pull call (`dashboard_update_user_plugin`), or its gateway
  restart for a host that runs the whole update; Conduit then runs the steps
  above itself. 429 after three starts in ten minutes. On a host that sets
  `CONDUIT_PUSH_MANAGED` nothing is pulled: 409, or only the restarts its new
  copy waits on (see the managed paragraph near the top). `force=true`
  (0.192.0+) accepts a caution verdict of Hermes' install scan for this
  update: only Hermes' pull reads it, and it still refuses a dangerous one.
  `version=0.340.0` goes up to that plugin version and no further; without it
  the update brings the newest.
- `POST /api/plugins/conduit_push/self/channel` keeps which versions this Hermes
  installs, answering `{ok, update_channel}`: `{"channel": "stable", "version":
  "0.340.0"}` stays on that version (Conduit names the one that came with the
  person's app, under Settings > Conduit plugin > Update notices), and
  `{"channel": "latest"}` follows every one. Hermes' update pulls whatever the
  plugin's git branch follows, its nightly one too, so on stable the branch
  follows that version's tag (`v0.340.0`) in place of `main`. It never goes back:
  a tag older than what's installed changes nothing, and a stable version named
  after a newer one is ignored. The choice is in
  `plugin-data/conduit_push/update-channel.json` in the root Hermes home and
  outlives a reinstall. 404 when the repository has no such version, 503 when it
  can't be reached, 409 on an install Hermes moves another way: a managed host,
  one pinned with `--ref` or installed from Hermes' catalog, a copy with no git
  checkout, or one on a branch of your own. `/capabilities` has the choice as
  `update_channel` (`{"channel": null}` before one is made), and leaves it out on
  those installs.
- `GET /api/plugins/conduit_push/self/update` answers `{ok, job, boot_id,
  loaded_version}`. `job.step` is `downloading`, `restarting_gateway`,
  `waiting_for_chats` (with `running_chats`), `restarting_dashboard`, `done`
  or `failed` (with `detail`, `failed_step` naming the step it failed in,
  and `code` for `consent_required`, `scan_blocked`, `pull_stalled` or
  `restart_needed`; a `restart_needed` job also has `restarts_skipped:
  true` (0.243.6+) when the host restarted neither the gateway nor the
  dashboard, so both still run the old plugin). `pull_stalled` (0.192.1+): Hermes' pull hadn't come
  back 16 minutes after it began, so the job stops reading as
  `downloading`.
  `local_edits_stashed: true`, in any step: the plugin's own local edits
  conflicted with the update, so Hermes' pull kept them in a git stash on
  the host and they're no longer in use.
  A `scan_blocked` job also has `scan_verdict` (`caution` can be accepted
  with `force=true`), `scan_findings` (the worst five: `severity`,
  `category`, `file`, `line`, `description`) and `scan_finding_count`.
  Chats still running after two hours fail the job with `restart_needed`:
  the new plugin is on disk and loads on the next dashboard restart.
- A gateway restart sent during a turn makes the gateway refuse new work
  until the turn ends (up to `agent.restart_after_turn_timeout`, 30 minutes
  by default), so Conduit couldn't reach it. The update first waits for the
  gateway's running work while it still serves: `restarting_gateway` with
  `gateway_stage: waiting` and `running_chats`, for up to 10 minutes, then
  restarts anyway (past that the gateway's own wait would only add to it). A restart that still meets work (a turn started
  meanwhile) shows `gateway_stage: draining` and is waited on until Hermes
  finishes it (up to two hours, then the update reports the restart
  failed), rather than failing after three minutes. A dashboard
  restarted during the wait restarts the gateway itself and ends the job.
- Where systemd runs the gateway as root from a system unit with no `User=`
  line (an LXC host, say), Hermes' own `hermes gateway restart` stops with
  "Refusing to install the gateway system service as root" before it
  restarts anything. When its log ends that way, the plugin restarts the
  gateway with `systemctl restart --no-block` instead for this update.
- `GET /api/plugins/conduit_push/self/gateway-work` names what a gateway
  restart waits on, for this update and for one Conduit runs itself (Restart
  Gateway in Settings, or an update on an older host): `{ok, units, count,
  draining, restart_timeout_s, restarts_by}`. Each unit has its `kind`
  (`chat`, `cron`, `managed`, `api`, `deferred`) and `elapsed_s`; a chat its
  `profile`, `bot`, `title`, `platform` and `session_id`, those it could read (`session_id` null when Conduit
  can't reach it), a cron run its `job_id` and, when it could read it, `title`. `restarts_by` is when
  the gateway restarts anyway, while it drains, from the dashboard's own
  profile's `agent.restart_after_turn_timeout`.
- `POST /api/plugins/conduit_push/self/gateway-work/restart-now` is Restart
  now: the update stops waiting for that work and restarts the gateway, and
  Conduit stops the chats it named (`session.interrupt`, which a draining
  gateway still takes). With `?force=true` it also restarts a gateway systemd
  runs with `systemctl restart --no-block`, which ends what's left after the
  gateway's stop drain (`agent.restart_drain_timeout`, 60 seconds by default);
  a draining restart can't be cut any other way. 501 off systemd; 429 after
  three forced restarts in five minutes.
- The job is kept in `conduit-self-update.json` in the Hermes root. The
  restarted dashboard marks it done and sends the profile that asked a
  notification saying which version is running, or why the update didn't
  finish, and that the local edits were stashed when they were.

Every version is listed in [CHANGELOG.md](CHANGELOG.md), which Conduit's update
notice reads. A version is made after each merge that brings a change note
(`changes/`), so every merge that changes what the plugin does is a release.

## Hermes Desktop plugins for Conduit for desktop (plugin 0.247+)

Conduit for desktop can run the plugins made for the Hermes desktop app
(`desktop-plugins/<name>/plugin.js`, or the `desktop/` half of a plugin in
`plugins/<name>/`), each one off until you turn it on in Conduit's Settings >
Skills & tools > Plugins. The plugin lists them and hands Conduit the file:

- `GET /api/plugins/conduit_push/desktop-plugins` answers
  `{"plugins": [{"name", "package", "bytes"}]}`: `package` names the agent
  plugin a desktop half belongs to and is null for a standalone one.
- `GET /api/plugins/conduit_push/desktop-plugins/source?name=<name>` answers
  that plugin's `plugin.js` as `text`, whole or not at all (16 MB at most).

Both only read. A half that Hermes Desktop or Hermes' Webapp already copied
into `desktop-plugins/` is read from there; otherwise it is read from the
package, the default profile's first. A `plugin.js` that is a link is never
read. Capability `desktop-plugins`.

## Conduit support and privacy

The repository also hosts the public Hermes Conduit support and privacy pages:

- [Hermes Conduit support](https://kaishi00.github.io/hermes-conduit-notifier/support/)
- [Hermes Conduit privacy policy](https://kaishi00.github.io/hermes-conduit-notifier/privacy/)

The static site source lives in [`docs/`](docs/).

## Development

The runtime uses only the Python standard library plus Hermes APIs. CI ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) runs the plugin and relay tests on every PR and every push to main. To run them locally:

```bash
pip install -r tests/requirements.txt
python -m pytest --rootdir=tests tests -n auto --dist worksteal
(cd relay && npm test)
```

Working on a feature with siblings in the app (a voice mode, the Watch, CarPlay)? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
