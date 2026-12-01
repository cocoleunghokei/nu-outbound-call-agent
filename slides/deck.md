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

<!-- slide 6 · layout: 20-next-steps · header: WHAT'S NEXT -->
# Where it goes next

01 **Your calendar** · It checks your schedule and books into open slots.

02 **Take over by voice** · Jump into the call from your laptop mic when you want to.

03 **Your own number** · Calls show up as you, not us.

Try it: nu-outbound-call-agent-frontend.vercel.app

> **Notes:** That was one call. Next, three things. Calendar: it reads your schedule, so it can say "you have class then" before accepting. Voice takeover: for the moments you want to step in yourself. And caller ID from your own number, so businesses recognise you. Thanks. We're Voca, and we'd love your questions.
