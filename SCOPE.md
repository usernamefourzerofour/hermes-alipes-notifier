# What this fork keeps

Alipes needs a smaller plugin than the original. This is what stays and what
goes, decided on 2026-12-30. **Everything on the "Remove" list has been taken
out** on this branch, `lean`, one feature per commit.

## Remove

| # | Feature | What it is |
|---|---------|------------|
| 1 | Workstreams | Parallel work sessions per bot |
| 2 | Pulse | The bot suggesting things on its own |
| 3 | Guests | Family and friends chatting with your bots |
| 4 | Studio | Video editing |
| 5 | Pages and Artifacts | Published pages and the file archive |
| 6 | Inbox and feeds | Reports collected in an inbox |
| 7 | Code | Terminal, git and project files |
| 8 | Photo search | The bot searching the phone's photos |
| 9 | Rooms with other people's agents | Links, invites and shared rooms |
| 10 | Computer control | Screen, mouse and browser on the user's computer |
| 11 | Event routes | Mail, chat and webhook events brought into a bot's chat |
| 17 | Cards and boards | Interactive cards, checklists and diff cards |
| 18a | Pet lines | The bot speaking through its pet |
| 18b | Predictions | Suggested replies and drafts |
| 18c | Reactions | The bot seeing and sending emoji reactions (Hermes still stores the user's own) |

## Keep

| # | Feature | What it is |
|---|---------|------------|
| 12 | Apple Watch | Calls and chats |
| 13 | Live voice | Gemini, GPT, Grok, Qwen and local, all for now |
| 14 | Hermes calls you | Calls from the bot, for now |
| 15 | Location and maps | Where the user is, places and routes |
| 16 | Phone data | Calendar, reminders, contacts, alarms and Shortcuts |
| 19 | Apple Health | Health data for the bot |
| 20 | Notifications | Replies, approvals, encryption and Lock Screen progress |
| 21 | Cron | Notifications and reports from scheduled jobs |
| 22 | Core | Pairing, chat sync, settings and updates |

## Checked while removing

- Approvals and question forms work without cards (17). The card format stays for
  the cards a recorded voice call keeps (`card_schema.py`).
- Watch calls (12) use code from live voice (13) and calls (14), which stay.
- Phone data (16) shared code with photo search (8); an older store still opens.
- Group chats between the user's own bots stay without 9. A room that still has
  someone else's agent in it keeps one fixed set of rules: no tools, nothing
  personal (`room_rules.py`).
- Files earlier versions kept on a host stay where they are; nothing here deletes
  them, except photo descriptions, which go with the phone's next sync or a wipe.

## Fixes from the original

Once code is gone, upstream's changes no longer merge cleanly. Fixes, security
fixes first, are then picked one at a time.
