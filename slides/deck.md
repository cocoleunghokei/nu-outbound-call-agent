<!-- slide 1 · layout: 01-cover · header: none -->
# Voca

An AI agent that calls for you, and loops you in for decisions.

NU Launch Labs · Coco, Harper, Steve, Lotto

> **Notes:** Hi, we're Voca. Quick show of hands: who has a call they've been putting off because they're in class or at work all day? Booking a doctor, moving a reservation. That's what we built for. Five slides, then we'll take a real call live.

---

<!-- slide 2 · layout: 19-claim-with-list (four points) · header: THE PROBLEM -->
# Some things still need a phone call.

You're in class. The office only takes calls.

**You're not free.** Booking and rescheduling happen during the hours you're busy.

**They give up.** Other AI callers hang up, or hand you the call live.

**You can't steer it.** Once it dials, you can't change your mind mid-call.

**You can't limit what it shares.** It gets all your details or none.

> **Notes:** Booking, cancelling, rescheduling: lots of businesses still only do it by phone, and only during the hours you're busy. AI callers exist, but when they hit something they don't know, like a time you didn't mention, they either hang up (Wajo) or make you take over the call yourself (Gemini). Neither works when you're sitting in a lecture. You can glance at your laptop, but you can't talk. Once they dial, you also can't steer them: if you change your mind ("4pm is fine too"), there's no way to tell the agent. And they get everything you've given them, all or nothing. You can't say "share my name, but ask me before giving out my date of birth".

---

<!-- slide 3 · layout: comparison table (no template match) · header: COMPETITORS -->
# No one else asks you mid-call.

| | When it gets stuck | Asks you mid-call? |
| --- | --- | --- |
| Wajo | Hangs up | No |
| Gemini | Makes you take over, live | No |
| Meta Muse | Asks before big actions, not mid-call | No |
| Instinct | Pushes through without asking | No |
| **Voca** | **Pauses, pings you, keeps the line open** | **Yes, one tap** |

Based on what each product publicly offers, Nov 2026.

> **Notes:** Other AI callers exist, and they all hit the same wall: the moment they're missing something. Wajo hangs up. Gemini hands the call back to you, live, out loud. Meta Muse checks with you before big actions, like sending an email or making a purchase, but it doesn't pause a live call to ask you. Instinct just pushes through without asking, which is how you end up booked at the wrong time. Voca is the only one that pauses, asks you with one tap, and keeps the business on the line. We also don't lock you into a device, and you choose per field what it may share.

---

<!-- slide 4 · layout: 16-timeline · header: HOW IT WORKS -->
# Pause, don't hang up.

1 **You set the goal** · "Move my doctor's appointment, before 3pm."
2 **It calls with only what you allow** · Ask-me-first details need your tap. It says it's an AI.
3 **Unsure? It holds the line** · "Let me check with Alex, one moment."
4 **You get a ping** · They offered Thu 4pm. You said before 3pm. [Accept 4pm] [Ask for Fri]
5 **The call carries on** · One tap. Booked, with a log of what it shared.

> **Notes:** Here's the loop. You tell it the goal once, and it already knows your profile. It calls with only the details you allow: anything you marked "Ask me first", like your date of birth, needs your tap before it's shared. It's upfront that it's an AI and that the call is transcribed. When the receptionist offers something that breaks your rules, it doesn't guess and it doesn't hang up. It says "one moment" and pings your laptop with the reason, not a score. You tap one button from your lecture and the call keeps going. If you don't answer in time, it only acts on a fallback you already approved, otherwise it ends politely and flags it for follow-up.

---

<!-- slide 5 · layout: 09-diagram-plate · header: UNDER THE HOOD -->
# Five services, one held line.

Web app (React · Vercel) → Backend (FastAPI · Railway · Supabase) → Vapi agent (speech · DeepSeek LLM · voice) → Twilio (phone network) → The business

**When it's unsure · "Thanks for holding" every 15 s**
1 The agent calls our ask_user tool
2 Backend locks the call and saves the ping in under 0.5 s
3 A card pops up in your open Voca tab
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

03 **Your people and places** · Save your doctor, art studio or usual restaurant once. Every call starts knowing them.

Try it: nu-outbound-call-agent-frontend.vercel.app

> **Notes:**
>
> - These three are planned, not built. They are the stretch (P1) items in docs/requirements.md.
>
> - Calendar (PC-9): connect Google Calendar with read-only access. Before the call, your free slots would fill in the time rules for you. During the call, an offered time that clashes with your calendar would count as a broken rule, so the agent would ask you ("They offered Tue 2pm, and you have class then").
>
> - Voice takeover (DC-12): you would join the live call from your laptop microphone and the agent would go silent until you hand it back. It is the hardest of the three, and we still need to confirm Vapi supports joining a live call this way.
>
> - Your people and places (extends ON-4, the extended profile): save the people and places you call often, such as your doctor (name, office, phone), your art studio or your usual restaurant, with details like dietary needs, party size and insurance. Each detail gets the same Share freely or Ask me first setting as the rest of your profile. To start a call you would pick "my doctor" instead of typing it all again.
>
> - Also later: your own number as caller ID, so businesses recognise you. It would need to be verified with Twilio first.
>
> - Also next, from our own testing: build the push sender for background tabs, test with real receptionists how long they will hold, and run the full test set after every change rather than only the cases a fix touched.
>
> - Sources: docs/requirements.md (PC-9, DC-12, ON-4, the stretch row).

---

<!-- slide 8 · layout: 19-claim-with-list (four points) · header: HOW IT DECIDES -->
# The AI talks. Code checks every decision.

12 checks before anything counts.

**Fits your rules.** Meets every rule you typed, or a fallback it names. Nothing missing.

**Needs your OK.** Money, never-agree items and anything new go to you.

**Checks with you, doesn't guess.** One counter-offer, then it checks with you.

**Reports only what was said.** Every date and name in your summary must match the call or your request. "Booked" needs the business's own words.

> **Notes:**
>
> - What the slide says: the AI does the talking, but every decision it makes (accept, counter-offer, ask you, end the call) goes through plain code first. If a check fails, the decision doesn't count and the AI is told what to do instead. That costs a few seconds of silence.
>
> - Why: in testing, the AI said "yes, that works" before writing anything down, and it counted 3pm as "before 3pm". So now it writes every offer down first, and code does the comparing.
>
> - How it sorts an offer: before any check runs, the AI puts each offer in one of three tiers, and each tier has one action. High: every rule is met, so it acts on its own. Medium: every rule is met but a preference is missed, so it acts and tells you, for example "Booked 7pm. No window seat, patio only." Low: a rule is broken with no fallback, something is missing, or it didn't understand. It asks the business to repeat (up to twice), or turns the offer down once and asks for something that fits; if that fails, it asks you.
>
> - The 12 checks, in the four groups on the slide. Each one stops the decision when:
>   - Fits your rules: (1) the offer breaks a rule you typed; (2) it takes a fallback without naming which one, or the offer doesn't fit it; (3) the offer leaves out something your rules need, such as the time.
>   - Needs your OK: (4) the business mentioned a deposit, fee or card hold and you haven't said yes; (5) for a never-agree item like "no nuts", the business hasn't clearly said the offer isn't that; (6) the business offered something your brief doesn't cover.
>   - Checks with you, doesn't guess: (7) it tries a second counter-offer before asking you; (8) it counters an offer that already fits; (9) it asks you about an offer that already fits; (10) it ends with "needs follow-up" without having asked you.
>   - Reports only what was said: (11) the date is not the day you asked for or one the business named; (12) the staff name is one the business never said.
>
> - After the call, a separate check decides the outcome you see. A call is marked "Booked" only if the business's own words back it up: a confirmation number, or the agreed date and time said together. A question ("7:30?") or a line with a refusal in it doesn't count. When in doubt, it's marked "Needs follow-up".
>
> - Your word changes things: a yes to a question, or a typed instruction like "4pm is fine too", lets the rule checks step aside. A typed instruction never unlocks money.
>
> - Separately, details you marked "ask me first" are never given to the AI at all, so it can't say them by mistake.
>
> - Sources: backend/app/calls/gates.py, decisions.py, scoring.py, backend/app/postcall/decide.py; backend/evals/incall/notes/ISSUES.md.

---

<!-- slide 9 · layout: 12-stat-row · header: BEHIND THE PAUSE -->
# One question, one answer, no dead air.

**0.5 s** · Our server answers the agent, so the line never stalls.

**15 s** · "Thanks for holding" plays while you decide.

**45 s** · Your time to reply. Tap or timeout: only one counts.

**5 s** · Said "let me check" but never asked? We ask for it.

Paused calls offer a call-back after 2 minutes.

> **Notes:**
>
> - When the agent needs you, our server saves the question and replies in under half a second, so the call doesn't stall.
>
> - The business is left waiting while you decide. We play "Thanks for holding" every 15 seconds and keep the line open through a minute of silence.
>
> - Your tap and the 45-second timeout could land at the same moment. Now only the first one counts; the other shows "too late".
>
> - If you stay paused for 2 minutes, it offers the business a call-back.
>
> - Not built yet: a phone notification when the tab is in the background.
>
> - Sources: backend/app/calls/ask.py, reply.py, sweeper.py, stall.py, commands.py, docs/tech-doc-during-call.md.

---

<!-- slide 10 · layout: 16-timeline · header: HOW WE TEST IT -->
# We test the real agent, without a phone.

1 **Real brief and prompt** · Built by the code a real call uses.
2 **A scripted business** · 71 situations, each played 3 times.
3 **Code checks the facts** · Right action, right date, no rule broken?
4 **Claude reads the rest** · Each run graded against what we expected.
5 **Fix, then test again** · Every fix written down. Scores on a public page.

> **Notes:**
>
> - Testing on real phone calls was slow and hard to repeat. We built a test that sends the real agent a scripted conversation, with no phone involved.
>
> - The AI can answer differently each time, so each of the 71 situations runs 3 times.
>
> - Code checks what it can: the right action, the right date, no money agreed. Claude grades the rest against answers we wrote before the run, and Lotto spot-checked the grades.
>
> - Two full runs on Nov 18 kept every safety rule in 91.7%, then 96.6% of runs. Re-runs of the fixed situations on Nov 30 passed 100%. We haven't re-run everything since.
>
> - Every run gets a written note of what we found and changed, and the scores are on a public page.
>
> - Still failing sometimes: calling a deposit a fee you ruled out, and taking about 3 seconds to speak after your reply, against a 2-second goal.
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
> - Code checks the facts: the model was unreliable at comparisons; it counted 3pm as "before 3pm". Now it writes each offer down as data, and 12 code checks run before any decision counts (listed in slide 8's notes). The model handles the conversation; code handles the checks.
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
