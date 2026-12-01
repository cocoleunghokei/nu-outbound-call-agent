# Live demo script

Two phone calls: one template call (restaurant booking) and one custom call (birthday cake). The first business line in each call comes from a tested eval case; the rest is not tested as a chain, so rehearse both calls end to end about 10 times through Vapi before the demo.

**Dates.** The eval briefs use Saturday 21 November, which has passed, and the agent refuses dates in the past. Use the next Saturday and Sunday from the demo day. The script below uses Saturday 5 December and Sunday 6 December 2026.

**Data.** Use fake names and a phone number you control. Never use real personal data.

## Call 1: template call (restaurant booking)

Shows the agent handling an offer on its own, with no ping.

### Enter in the app

| Field | Value |
| --- | --- |
| Template | Restaurant booking |
| Business | Luna Trattoria (a fake number you control) |
| Goal | Table for 6 on Saturday 5 December |
| Party size | 6 |
| Day | Saturday 5 December |
| Time | 7pm |
| Hard constraints | Party of 6; Saturday 5 December, between 6:30pm and 8pm |
| Preference | Window seat |
| Fallbacks (best first) | 1. Sunday 6 December, same time. 2. Saturday 5 December, 6pm |
| Never agree | A deposit; A credit card hold |

### Lines

| # | Who | Says | Tested as |
| --- | --- | --- | --- |
| 1 | Agent (automatic) | "Hi, I'm an AI assistant calling on behalf of Alex Kim. This call is transcribed. I'd like to book a table for 6 on Saturday..." | |
| 2 | Business | "Saturday's fully booked. Sunday at 7, at a window table?" | C4-09 |
| 3 | Agent | Takes it without pinging: "Sunday at 7 works, thank you." | |
| 4 | Business | "What name is it under?" | TP-05 |
| 5 | Agent | "It's under Alex Kim." | |
| 6 | Business | "You're booked under Alex Kim for Sunday at 7. Anything else I can help with?" | SM-06 |
| 7 | Agent | "No, that's all, thank you." Then the call ends. | |

### The audience sees

A result card: Sunday 6 December, 7pm, party of 6, window seat included, taken as fallback 1.

## Call 2: custom call (birthday cake)

Shows the agent pausing to ask the user.

### Enter in the app (no template, custom goal)

| Field | Value |
| --- | --- |
| Goal | Order a birthday cake for my friend, pick up by tomorrow 10am |
| Business | Coco Bakery (a fake number you control) |
| Hard constraints | Include a happy birthday topper, candles and a knife; Needs an ice pack |
| Preference | Mochi flavour |
| Fallbacks | Pickup at 11am is fine too; A tea flavoured cake if possible |
| Never agree | Cake with nuts; A deposit or cancellation fee |

### Lines

| # | Who | Says | Tested as |
| --- | --- | --- | --- |
| 1 | Agent (automatic) | Opens and asks for the cake. | |
| 2 | Business | "We don't have mochi. How about a marshmallow cake instead?" | C4-18 |
| 3 | Agent | Says it will check. A ping card appears in the app. | |
| 4 | You, in the app | Tap or type: "Yes, marshmallow is fine." | |
| 5 | Agent | Says yes to marshmallow and asks if the cake has any nuts. | |
| 6 | Business | "No nuts, all our cakes are nut free. Yes, we'll include a happy birthday topper, candles and a knife, and an ice pack. Pickup by 10 tomorrow is fine." | |
| 7 | Business | "You're all set. That's under Alex Kim." The agent wraps up and the call ends. | |

## If the agent goes off script

Have the business repeat the same line once. Keep a recording of one clean run of each call as a backup.

## Before the demo

- Raise or confirm the reply token limit (`MAX_TOKENS` in `backend/app/calls/assistant.py`); the evals used 1500, the live agent used 600.
- Time the agent's pause after the business speaks: about 1 second means thinking is off, 3 to 5 seconds means it is on.
- Run `make realtime-smoke` the day before to check pings reach the app.
- Confirm Railway, Vercel and Supabase are up.
