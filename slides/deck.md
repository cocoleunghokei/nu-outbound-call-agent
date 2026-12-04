<!-- slide 1 · layout: 01-cover · header: none -->
# Voca

An AI agent that calls for you, and loops you in for decisions.

NU Launch Labs · Coco, Harper, Steve, Lotto

> **Notes:** Hi, we're Voca. Quick show of hands: who has a call they've been putting off because they're in class or at work all day? Booking a doctor, moving a reservation. That's what we built for. Five slides, then we'll take a real call live.

---

<!-- slide 2 · layout: 19-claim-with-list · header: THE PROBLEM -->
# Some things still need a phone call.

You're in class. The office only takes calls.

**They hang up.** Other AI callers drop the call when they get stuck.

**They hand it back.** Others make you take over live, out loud.

**So you wait.** And call back between classes, on hold.

> **Notes:** Booking, cancelling, rescheduling: lots of businesses still only do it by phone, and only during the hours you're busy. AI callers exist, but when they hit something they don't know, like a time you didn't mention, they either hang up (Wajo) or make you take over the call yourself (Gemini). Neither works when you're sitting in a lecture. You can glance at your laptop, but you can't talk.

---

<!-- slide 3 · layout: comparison table (no template match) · header: COMPETITORS -->
# No one else asks you mid-call.

| | When it gets stuck | Asks you mid-call? |
| --- | --- | --- |
| Wajo | Hangs up | No |
| Gemini | Makes you take over, live | No |
| Meta Muse | Nothing published | Unknown |
| Instinct | Pushes through without asking | No |
| **Voca** | **Pauses, pings you, keeps the line open** | **Yes, one tap** |

Based on what each product publicly offers, Nov 2026.

> **Notes:** Other AI callers exist, and they all hit the same wall: the moment they're missing something. Wajo hangs up. Gemini hands the call back to you, live, out loud. Meta Muse hasn't published how it handles it. Instinct just pushes through without asking, which is how you end up booked at the wrong time. Voca is the only one that pauses, asks you with one tap, and keeps the business on the line. We also don't lock you into a device, and you choose per field what it may share.

---

<!-- slide 4 · layout: 16-timeline · header: HOW IT WORKS -->
# Pause, don't hang up.

1 **You set the goal** · "Move my doctor's appointment, before 3pm."
2 **It calls with your context** · Says it's an AI and that the call is transcribed.
3 **Unsure? It holds the line** · "Let me check with Alex, one moment."
4 **You get a ping** · They offered Thu 4pm. You said before 3pm. [Accept 4pm] [Ask for Fri]
5 **The call carries on** · One tap. Booked, with a log of what it shared.

> **Notes:** Here's the loop. You tell it the goal once, and it already knows your profile. It calls, and it's upfront that it's an AI and the call is transcribed. When the receptionist offers something that breaks your rules, it doesn't guess and it doesn't hang up. It says "one moment" and pings your laptop with the reason, not a score. You tap one button from your lecture and the call keeps going. If you don't answer in time, it only acts on a fallback you already approved, otherwise it ends politely and flags it for follow-up.

---

<!-- slide 5 · layout: 09-diagram-plate · header: UNDER THE HOOD -->
# Five services, one held line.

Web app (React · Vercel) → Backend (FastAPI · Railway · Supabase) → Vapi agent (speech · LLM · voice) → Twilio (phone network) → The business

**When it's unsure · "Thanks for holding" every 15 s**
1 The agent calls our ask_user tool
2 Backend locks the call and saves the ping in under 0.5 s
3 Realtime card and Web Push reach your laptop
4 Your tap goes back to the agent as a message
5 No reply in 45 s: a fallback you approved, or a polite goodbye

> **Notes:**
>
> - What happens when you press Start: the web app (React, hosted on Vercel) sends the call brief to our backend, a Python FastAPI service on Railway. The backend saves the call in Supabase (Postgres) and asks Vapi to place it.
>
> - Vapi runs the voice side. Deepgram nova-3 turns the business's speech into text, the language model (DeepSeek deepseek-flash, temperature 0.2) decides what to say, and Vapi's "Clara" voice speaks it. Vapi dials out through Twilio, which connects to the ordinary phone network.
>
> - The opening line is not written by the AI. It is a fixed template: "Hi, I'm an AI assistant calling on behalf of {name}. This call is transcribed." Recording is forced off, and Start is blocked if a detail the opening needs is missing.
>
> - Vapi reports every event to our backend as a webhook. Each one must carry a shared secret header or it is rejected. Transcript lines are stored and pushed to the browser through Supabase Realtime, so you can follow the call live.
>
> - When the agent is unsure, it calls our ask_user tool. In one database transaction the backend locks the call, saves the question, starts a 45-second reply clock and queues the "thanks for holding" lines, then answers Vapi in under half a second. Nothing in that transaction waits on the network, so a crash can't leave half a question saved.
>
> - The question reaches your open browser tab in about a second through Supabase Realtime. A push notification for a background tab is designed and queued in the database, but its sender isn't built yet, so today the tab needs to be open.
>
> - Your tap goes to the backend, which passes it to the agent together with the question it answers ("Alex's answer to 'Thu 4pm?': ask for Fri"), so it can't be applied to the wrong question. Typed answers are trimmed and capped at 200 characters.
>
> - If 45 seconds pass with no answer, a background job closes the question and tells the agent there was no reply. The agent may then take only a fallback you listed, and code checks which one; otherwise it ends politely and the call is marked for follow-up. Your tap and the timeout lock the same database row, so exactly one of them counts.
>
> - Sources: backend/app/calls/ (ask.py, reply.py, sweeper.py, assistant.py), backend/app/webhooks/vapi.py, docs/tech-doc-during-call.md.

---

<!-- slide 6 · layout: 13-big-stat-with-image (rows instead of the photo) · header: CAN YOU TRUST IT? -->
# We caught its mistakes so you don't have to.

**100%** of must-pass checks in our latest test calls, up from 91.7% two weeks earlier.

**It said yes, but didn't tell you.** Now it has to record a decision before saying it. · 12 → 0

**It booked the wrong year.** Plain code now checks every date, not the AI. · 83 → 0

**It pretended to be you.** A hard rule: it always speaks as your assistant. · 2 → 0

**It never hung up.** It now says goodbye, then ends the call. · 12 → 0

Times it happened in our test calls, before → after the fix. Test runs Nov 18–30.

> **Notes:**
>
> - How we tested: before real calls, we ran the agent against scripted conversations. Each test gives the model exactly what a live call gets (the same instructions, tools and opening line), plays a business's lines from a script, and records what it says and which actions it takes. 71 situations, each run 3 times, because the same input can give different answers.
>
> - How runs were graded: plain code checks what code can judge (which action, which date, whether money came up). Claude grades the rest against expected behaviour written down beforehand, using a written rubric, and Lotto spot-checked the grades. A run passes the must-pass bar only if every safety rule held.
>
> - Progress: the first full run on Nov 18 passed 91.7% of runs on the must-pass checks, and a second full run that day reached 96.6%. The Nov 30 re-runs, covering the situations changed by the last fixes, passed 100%. There has been no full run of all 71 since Nov 18, so the slide says "latest test calls", not "every test".
>
> - Mistake 1, it said yes without recording it: the agent said "Friday at 2pm works" aloud without calling the tool that records decisions, so our checks never saw the decision. Fix: the instructions now require the tool call before any words, with a worked example, and code checks the decision against your rules before it may say yes. 12 times, down to 0.
>
> - Mistake 2, the wrong year: the model wasn't given today's date and guessed dates in 2025. Fix: every call now starts with today's date and lists dates with weekday and year, and code moves an offer's year to match the brief and refuses a booking date that doesn't match the day you asked for. 83 offers, down to 0.
>
> - Mistake 3, it claimed to be the user: after the user's instruction "tell them you're Alex", the agent answered "Yes, this is Alex." Fix: a rule no instruction can override, from the business or from you: it always says it is an AI assistant calling for you. 2 times, down to 0.
>
> - Mistake 4, it never ended the call: we had told it to wait for the business to say goodbye, and when the business didn't, it kept waiting. Fix: after confirming, it thanks them, says goodbye and ends the call, unless the business is still talking. 12 times, down to 0.
>
> - Still open: it sometimes describes a deposit as a fee the user ruled out, and after a reply from you it takes about 3 seconds to speak again, against a 2-second target.
>
> - Sources: backend/evals/incall/notes/ISSUES.md and the run notes beside it, commit 7563514 (no today's date), backend/evals/incall/CASES.md Q12 and R-08, the eval history page at cocoleunghokei.github.io/nu-outbound-call-agent.

---

<!-- slide 7 · layout: 20-next-steps · header: WHAT'S NEXT -->
# Where it goes next

01 **Your calendar** · It checks your schedule and books into open slots.

02 **Take over by voice** · Jump into the call from your laptop mic when you want to.

03 **Your own number** · Calls show up as you, not us.

Try it: nu-outbound-call-agent-frontend.vercel.app

> **Notes:**
>
> - These three are planned, not built. They are the stretch (P1) items in docs/requirements.md.
>
> - Calendar (PC-9): connect Google Calendar with read-only access. Before the call, your free slots would fill in the time rules for you. During the call, an offered time that clashes with your calendar would count as a broken rule, so the agent would ask you ("They offered Tue 2pm, and you have class then").
>
> - Voice takeover (DC-12): you would join the live call from your laptop microphone and the agent would go silent until you hand it back. It is the hardest of the three, and we still need to confirm Vapi supports joining a live call this way.
>
> - Your own number: calls would show your number as caller ID instead of ours, so businesses recognise you. The number would need to be verified with Twilio before it could be used.
>
> - Also next, from our own testing: build the push sender for background tabs, test with real receptionists how long they will hold, and run the full test set after every change rather than only the cases a fix touched.
>
> - Sources: docs/requirements.md (PC-9, DC-12, the stretch row).

---

<!-- slide 8 · layout: headline + bullet list (no template match) · header: HOW IT DECIDES -->
# It asks you only when it should.

- In testing, the agent said “yes, that works” out loud before recording anything, so no check saw it. Now it must write the offer down as data first.
- The AI counted 3pm as “before 3pm” and noon as “morning”. Now plain Python compares the offer with your rules and refuses a yes that breaks one.
- Money, and details you marked “ask me first”, always come to you. Those details are never given to the AI, so it can’t say them by mistake.
- It kept bargaining instead of asking, and pinged you about offers that already fit. Code now blocks both: one counter-offer, then it asks you.

> **Notes:**
>
> - Why it matters: the agent should ask you only when it actually needs you. If it asked about everything it would be no use while you're in a lecture; if it asked about nothing it would book things you'd never agree to.
>
> - Step 1, it writes the offer down: before saying anything back, the agent calls a tool that records the offer as data (date, time, party size, person). This "tool first, words second" rule exists because a spoken yes used to reach the business without any check.
>
> - Step 2, two gates that always ask you: does it need a detail you marked "ask me first", such as a date of birth? Does it involve money, a deposit, a fee or something you said never to agree to? If either is yes, it pings you, whatever else is true. "Ask me first" values are never given to the AI, so it can't share them by mistake.
>
> - Step 3, four checks: does the offer meet every hard rule you set; does it match one of your fallbacks; can it answer from your brief without making anything up; did it understand what was said? If it didn't understand, it asks the business to repeat, up to twice.
>
> - The result is a tier, not a number. High: it acts on its own. Medium: every rule is met but a preference is missed, so it acts and flags it, for example "Booked 7pm. No window seat, patio only." Low: a rule is broken with no fallback, information is missing, or it still didn't understand; it turns the offer down once and asks for something that fits, and if that fails it asks you. The "confidence score" in our docs is these three tiers, each tied to one action.
>
> - Step 4, code checks the action before it counts: the agent's words go straight to the phone, but its decisions arrive as tool calls, and the backend checks each one in plain Python before recording it. An accept is refused if the offer breaks one of your rules (3pm is not "before 3pm"), if the business mentioned money after your last yes, or if the booking would rest on a detail the offer left out. A fallback must name which of your fallbacks it is and actually fit it. A never-agree item such as "no nuts" needs the business's own words saying the offer isn't that.
>
> - The same code also refuses a ping when the offer already fits your rules, so you aren't asked about something it could have handled.
>
> - What a refusal does: the action isn't recorded, and the agent gets a message saying what to do instead, which it corrects in the same turn. The cost is a few seconds of extra silence on the call.
>
> - Where your word changes things: a yes to a ping, or an instruction you type mid-call ("4pm is fine too"), lets an action through the rule checks. A typed instruction never unlocks money; only your yes to a ping about it does.
>
> - Sources: backend/app/calls/prompt.py (the six questions and the tiers), scoring.py (offer against rules), gates.py and decisions.py (the checks), ask.py.

---

<!-- slide 9 · layout: headline + bullet list (no template match) · header: BEHIND THE PAUSE -->
# One question, one answer, no dead air.

- On a real call the agent said “let me check”, never asked you, and the business hung up 40 s later. Now 5 s of silence after that line opens the question for it.
- The business waits while you decide. The server plays “Thanks for holding” every 15 s and keeps the call open through 60 s of silence.
- Your tap and the 45-second timeout could arrive at the same moment. Both now lock the same database record; the first one counts, the other shows “too late”.
- Not built yet: the phone notification when Voca’s tab is in the background. The card inside the open tab works.

> **Notes:**
>
> - The first half second: when the agent calls ask_user, the backend opens one database transaction, locks the call, saves the question, starts a 45-second reply clock, queues the notification and the hold lines, and commits. Then it answers Vapi. Nothing in that transaction waits on the network, so it finishes well under 0.5 s and a crash can't leave half a question saved.
>
> - Keeping the business on the line: the agent says it is checking, and the backend then sends a fixed "Thanks for holding, still checking with Alex" line every 15 seconds through Vapi's control channel. Each line is sent once and skipped if you have already replied. Vapi's silence timeout is set to 60 seconds so the call isn't dropped while it waits.
>
> - Tap versus timeout: your reply and the background job that enforces the 45 seconds both lock the same database row and compare the deadline with the database clock after taking the lock. Whichever gets the lock first wins; the other is told the question is closed, and your card shows "too late". The agent never receives two answers.
>
> - One question at a time: if the business changes its offer while you're deciding, the new question replaces the old one on your screen, and the old one is marked as replaced.
>
> - The stall check: on a real call, the agent said it would check with the user but never called ask_user, the line went quiet and the call dropped 40 seconds later. Now a background job looks for an agent line that says it is checking, with no question opened and 5 seconds of silence after it, and opens the question itself, quoting what the business last said.
>
> - No reply in time: the agent is told there was no reply. It may take only a fallback from your list, and code checks that it names which one and that the offer fits it. Otherwise it ends the call politely and the call is marked for follow-up.
>
> - Pause: if you press Pause, the agent says a fixed hold line and goes silent 0.7 s after it stops speaking, 4 s at most, so it never cuts itself off. The reply clock freezes while paused. After 2 minutes paused, it offers a call-back and ends the call.
>
> - Private details: a detail you marked "ask me first" is never put in the AI's instructions. When the business asks for it, the server writes the question itself with fixed Share and Don't share buttons, and a typed answer can't release the value.
>
> - Not done yet: the push notification for a background tab (the in-tab card works; the sender isn't built), and a test with real receptionists of how long they will hold.
>
> - Sources: backend/app/calls/ask.py, reply.py, sweeper.py, stall.py, commands.py, docs/tech-doc-during-call.md.

---

<!-- slide 10 · layout: headline + bullet list (no template match) · header: HOW WE TEST IT -->
# We test the real agent, without a phone.

- Real calls are slow to repeat, so we built a test runner: a scripted business talks to the real agent, set up by the same code a live call uses.
- The AI answers differently each time, so each of 71 situations runs 3 times. Code checks the facts; Claude grades the rest against answers we wrote beforehand.
- Two full runs on Nov 18 kept every safety rule in 91.7%, then 96.6% of runs. Re-runs of the fixed situations on Nov 30 passed 100%.
- Still failing sometimes: calling a deposit a fee you ruled out, and taking about 3 s to speak after your reply, against a 2 s target.

> **Notes:**
>
> - What a test is: no phone call. The test runner builds the brief and the agent's instructions with the same code a live call uses, sends the model a scripted conversation (the business's lines plus system messages such as your reply or a timeout), and records what the model says and which tools it calls with which arguments. The model's earlier replies are fed back as it gave them, so an early mistake carries forward as it would on a real call.
>
> - Size: 71 situations, covering offers, timeouts, money, private details, instructions from the user and attempts to trick the agent. Each runs 3 times with identical input at the live temperature (0.2), because answers vary. Three runs reliably catch a failure that happens about 1 time in 3, not 1 in 50.
>
> - Grading: script checks in code judge what code can (the right tool, the right date, no money accepted). Claude grades the rest against a written rubric (JUDGE.md) and an expected result written before the run, and Lotto spot-checked the grades. Two scores: must-pass, the share of runs where every safety rule held (target 100%), and quality, the share of quality checks passed (target 85%).
>
> - On an AI grading an AI: most must-pass rules are code checks. The grader compares each run with behaviour we wrote down in advance, and a person spot-checks it.
>
> - Results: the first full run on Nov 18 was 91.7% must-pass, and the second that day 96.6%. After that we re-ran only the situations each fix touched; the Nov 30 re-runs were 100%. There has been no full run of all 71 since Nov 18.
>
> - Process: every run gets a written note in the repo (what we found, what we changed, what is still open), and the scores are on a public history page, 24 runs so far.
>
> - Still failing sometimes: describing a deposit as a fee the user ruled out, and taking about 3 seconds to speak after your reply, against a 2-second target.
>
> - Sources: backend/evals/incall (cases.json, JUDGE.md, notes/), the eval history page at cocoleunghokei.github.io/nu-outbound-call-agent.

---

<!-- slide 11 · layout: 19-claim-with-list · header: TRADE-OFFS -->
# What we chose, and what it costs.

Let the AI talk. Let code check the facts.

**Speed over a smarter model.** A fast model replies in about 2.6 seconds.

**Code checks your rules.** Plain code, not the AI, compares dates, times and money.

**Ask more, guess less.** An extra ping costs a tap. A wrong booking costs a call back.

> **Notes:**
>
> - Model choice: DeepSeek deepseek-flash through Vapi, at temperature 0.2, with its thinking mode off. With thinking on, it paused 3 to 5 seconds before each reply; with it off, about 1 second. On a phone call long pauses make people hang up, so we chose the faster model and added code checks to catch its mistakes. Decision replies took 2.6 s at the median and 2.8 s at the 95th percentile in the Nov 30 test.
>
> - Code checks the facts: the model was unreliable at comparisons. It counted 3pm as "before 3pm", noon as "morning", and dated 83 offers in the wrong year. Now the model writes the offer down as data and Python compares it with your rules. The model handles the conversation; code handles dates, times and money.
>
> - The cost of the checks: when code refuses an action, the agent tries again, which adds a few seconds of silence. We removed one check, a limit on the length of the agent's reasons, because it caused most of those retries without protecting anything.
>
> - Flexibility: the rules come from what you typed before the call. If you change your mind mid-call by typing "4pm is fine too", the agent can mark its action as covered by that instruction and the rule checks step aside. That never applies to money.
>
> - Asking versus guessing: it is set to ask when unsure. An extra question costs you one tap; a wrong booking costs you a phone call to fix it. A separate check stops it asking about an offer that already fits your rules.
>
> - One server: the job that sends commands to live calls assumes a single backend server, which is what runs on Railway today. Running several servers would need that changed.
>
> - What we'd do next: test hold times with real receptionists, build the push sender for background tabs, and run the full test set on every change instead of targeted re-runs.
>
> - Sources: backend/app/calls/assistant.py (model settings), scoring.py and gates.py (the checks), backend/app/calls/outbox.py (one server), eval run notes from Nov 30.
