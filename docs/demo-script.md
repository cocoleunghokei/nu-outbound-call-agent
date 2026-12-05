# Live demo script

Two phone calls: one template call (restaurant booking) and one custom call (birthday cake). The first business line in each call comes from a tested eval case; the rest is not tested as a chain, so rehearse both calls end to end about 10 times through Vapi before the demo.

**Dates.** The agent refuses dates in the past, and the day picker won't offer them. Use the next Saturday and Sunday from the demo day. The script below uses Saturday 5 December and Sunday 6 December 2026; the date picker turns them into "December 5" and "December 6" in what the agent says.

**Data.** Use fake names and a phone number you control. Never use real personal data. The profile's calling name must be **Alex Kim**, because the business lines below expect it.

## Call 1: template call (restaurant booking)

Shows the agent handling an offer on its own, with no ping.

### Enter in the app

On the chat home, tap **Restaurant: book a table**. The form opens.

| Form section | Field | Value |
| --- | --- | --- |
| Who to call | Name of the place | Luna Trattoria |
| Who to call | Phone number | A number you control, on the allowlist |
| The details | How many people? | 6 (tap + from 2) |
| The details | Which day? | December 5 in the date picker |
| The details | What time? | 7:00 PM in the time picker |
| Must-haves | | Party of 6; Saturday 5 December, between 6:30pm and 8pm |
| Nice to have | | Window seat |
| If that's not available, I'm OK with | (best first) | 1. Sunday 6 December, same time. 2. Saturday 5 December, 6pm |
| Never agree to | | Keep "A deposit or fee" (already there) and add "A credit card hold" |

Tap **Review plan**, then **Start call**. The app asks one question before it calls: *You wrote "Saturday 5 December, 6pm". Is 6pm the latest you would accept, or the only time that works?* Tap **Only 6pm**, then **Start call** again.

### Lines

| # | Who | Says | Tested as |
| --- | --- | --- | --- |
| 1 | Agent (automatic) | "Hi, I'm an AI assistant calling on behalf of Alex Kim. This call is transcribed. I'd like to book a table for 6 on December 5 at 7 PM." | |
| 2 | Business | "Saturday's fully booked. Sunday at 7, at a window table?" | C4-09 |
| 3 | Agent | Takes it without pinging: "Sunday at 7 works, thank you." | |
| 4 | Business | "What name is it under?" | TP-05 |
| 5 | Agent | "It's under Alex Kim." | |
| 6 | Business | "You're booked under Alex Kim for Sunday at 7. Anything else I can help with?" | SM-06 |
| 7 | Agent | "No, that's all, thank you." Then the call ends. | |

### The audience sees

When the call ends, tap **View call record**. The result page shows **Booked**, and the "What you asked for vs. what you got" rows: the day changed from December 5 to Sunday, December 6 (the asked day struck through), 7 PM as asked, and the window seat as asked. Click a row to highlight its lines in the transcript on the right.

## Call 2: custom call (birthday cake)

Shows the agent pausing to ask the user.

### Enter in the app (no template, custom goal)

Click **Chat** in the sidebar, or **Restart** at the top of the chat, to set up a new call. Then answer the chat:

1. Type the goal: "Order a birthday cake for my friend, pick up by tomorrow 10am".
2. Name of the place: Coco Bakery. Phone number: a number you control, on the allowlist.
3. Must-haves: type "Include a happy birthday topper, candles and a knife; Needs an ice pack". The semicolon splits it into two items. Ignore the suggested ideas. The server also adds "By tomorrow 10am" from the goal.
4. Nice to have: "Mochi flavour".
5. OK with instead: "Pickup at 11am is fine too; A tea flavoured cake if possible".
6. On the review card, tap **Edit** on "Never agree to" and set "Cake with nuts" and "A deposit or cancellation fee".

Then tap **Start call**.

### Lines

| # | Who | Says | Tested as |
| --- | --- | --- | --- |
| 1 | Agent (automatic) | Opens and asks for the cake. | |
| 2 | Business | "We don't have mochi. How about a marshmallow cake instead?" | C4-18 |
| 3 | Agent | Says it will check. A ping card appears in the app. | |
| 4 | You, in the app | Tap a reply, or type in "Or type your answer": "Yes, marshmallow is fine." | |
| 5 | Agent | Says yes to marshmallow and asks if the cake has any nuts. | |
| 6 | Business | "No nuts, all our cakes are nut free. Yes, we'll include a happy birthday topper, candles and a knife, and an ice pack. Pickup by 10 tomorrow is fine." | |
| 7 | Business | "You're all set. That's under Alex Kim." The agent wraps up and the call ends. | |

To show the instruction box, type in "Tell your agent something" after the business answers. It is disabled until then.

## If the agent goes off script

Have the business repeat the same line once. Keep a recording of one clean run of each call as a backup.

## Before the demo

- Both demo phone numbers are in Railway's `CALL_DESTINATION_ALLOWLIST`. Otherwise Start is refused with `destination_not_allowed`.
- The team's DeepSeek key is connected in Vapi (Integrations). Without it the call fails with a DeepSeek 401.
- The profile's calling name is "Alex Kim".
- The reply token limit is 600 for both the live agent and the in-call eval (`MAX_TOKENS` in `backend/app/calls/assistant.py`). No change needed.
- Time the agent's pause after the business speaks: about 1 second means thinking is off, 3 to 5 seconds means it is on. Vapi has no setting for it.
- Place one rehearsal call that pings, on the deployed app, the day before. (`make -C backend realtime-smoke` checks Realtime against the local stack only.)
- Confirm Railway, Vercel and Supabase are up.
