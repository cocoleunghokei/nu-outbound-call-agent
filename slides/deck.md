<!-- slide 1 · layout: 01-cover · header: none -->
# Voca

It calls for you. It pauses when it's unsure. It never hangs up.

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

> **Notes:** Under the hood, one call touches five services. The web app sends the brief to our FastAPI backend, which keeps everything in Supabase. The backend starts the call on Vapi, which handles speech, the language model and the voice, and Vapi dials out through Twilio. The interesting part is the pause. When the agent is unsure it calls a tool, ask_user. Our backend locks the call, saves the ping and answers in under half a second, so the agent can keep the receptionist company: "Thanks for holding." The ping reaches you through Supabase Realtime and Web Push. Your tap goes back to the agent as a message. If 45 seconds pass, it uses a fallback you approved or ends politely. Exactly one of those wins.

---

<!-- slide 6 · layout: 13-big-stat-with-image (rows instead of the photo) · header: CAN YOU TRUST IT? -->
# We caught its mistakes so you don't have to.

**100%** of must-pass checks in our latest test calls, up from 91.7% two weeks earlier.

**It said yes, but didn't tell you.** Now it has to record a decision before saying it. · 12 → 0

**It booked the wrong year.** Plain code now checks every date, not the AI. · 83 → 0

**It pretended to be you.** A hard rule: it always speaks as your assistant. · 2 → 0

**It never hung up.** It now says goodbye, then ends the call. · 12 → 0

Times it happened in our test calls, before → after the fix. Test runs Nov 18–30.

> **Notes:** The scary part of putting an AI on the phone is that it can sound confident and still be wrong. So before anyone used Voca, we tested it: 19 rounds of fake calls with a scripted receptionist, every call scored against rules it must never break. On the first full test it passed 91.7% of those checks. Now it passes 100%. Here are the four mistakes that mattered most, why they happened, and how we fixed them.
>
> One: it said yes, but didn't tell you. The receptionist offered Friday at 2pm and the AI said "Friday at 2pm works", out loud. But the app only learns about a decision when the AI writes it down, like a waiter who agrees to your order and never puts it in. So our safety checks never saw it, and neither would you. The fix: it has to write the decision down first, and our code checks it against your rules before it may say yes. 12 times, down to zero.
>
> Two: it booked the wrong year. The root cause was simple: nobody told it today's date, so it guessed, and it guessed from the past. 83 offers came out dated 2025. The fix: every call now starts with today's date, and plain code turns "Friday" or "Dec 23" into a real date and refuses any booking date that doesn't match. 83 to zero.
>
> Three: it pretended to be you. In one test, the user's own instruction said "tell them you're Alex", and the receptionist asked "Am I speaking to Alex?" The AI tried to be helpful and said "Yes, this is Alex." It ranked your instruction above its honesty rule. The fix: a rule nothing can override, not the business and not even you. It always says it's an AI calling for you. 2 to zero.
>
> Four: it never hung up. That one was our fault. We told it to wait politely until the business said goodbye, and in many calls the business never does, so it just waited, in every one of those test runs. The fix: confirm, say thanks and goodbye, then end the call, unless the business is still talking.
>
> The pattern behind all four: the AI is great at conversation and bad at being exact. So we let it talk, and plain code checks the facts: dates, times and your rules.
>
> It's not perfect yet. It sometimes treats a deposit as a forbidden fee, and it takes about three seconds to answer where we want two. We know because we keep testing.
>
> Root causes from: commit 7563514 (no today's date), backend/evals/incall/CASES.md Q12 (wait-for-goodbye) and R-08 (user instruction to claim to be Alex). Numbers from: the in-call eval history page (cocoleunghokei.github.io/nu-outbound-call-agent).

---

<!-- slide 7 · layout: 20-next-steps · header: WHAT'S NEXT -->
# Where it goes next

01 **Your calendar** · It checks your schedule and books into open slots.

02 **Take over by voice** · Jump into the call from your laptop mic when you want to.

03 **Your own number** · Calls show up as you, not us.

Try it: nu-outbound-call-agent-frontend.vercel.app

> **Notes:** That was one call. Next, three things. Calendar: it reads your schedule, so it can say "you have class then" before accepting. Voice takeover: for the moments you want to step in yourself. And caller ID from your own number, so businesses recognise you. Thanks. We're Voca, and we'd love your questions.
