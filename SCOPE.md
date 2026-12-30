# What this fork keeps

Alipes needs a smaller plugin than the original. This is what stays and what
goes, decided on 2026-12-30. **Nothing on the "Remove" list has been taken out
yet**, except that workstreams are already switched off.

## Remove

| # | Feature | What it is |
|---|---------|------------|
| 1 | Workstreams | Parallel work sessions per bot (already off) |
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

## Check before removing

- Approvals and question forms must keep working without cards (17).
- Watch calls (12) use code from live voice (13) and calls (14).
- Phone data (16) shares code with photo search (8).
- Group chats between the user's own bots must survive removing 9.

## Fixes from the original

Once code is gone, upstream's changes no longer merge cleanly. Fixes, security
fixes first, are then picked one at a time.
