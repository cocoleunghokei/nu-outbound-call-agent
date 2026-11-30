<!-- slide 1 · layout: 01-cover · header: none -->
# [NAME]

It calls for you. It pauses when it's unsure. It never hangs up.

NU Launch Labs · Coco, Harper, Steve, Siddhi, Kevin

> **Notes:** Hi, we're [NAME]. Quick show of hands: who has a call they've been putting off because they're in class or at work all day? Booking a doctor, moving a reservation. That's what we built for. Five slides, then we'll take a real call live.

---

<!-- slide 2 · layout: 19-claim-with-list · header: THE PROBLEM -->
# Some things still need a phone call.

You're in class. The office only takes calls.

**They hang up.** Other AI callers drop the call when they get stuck.

**They hand it back.** Others make you take over live, out loud.

**So you wait.** And call back between classes, on hold.

> **Notes:** Booking, cancelling, rescheduling: lots of businesses still only do it by phone, and only during the hours you're busy. AI callers exist, but when they hit something they don't know, like a time you didn't mention, they either hang up (Wajo) or make you take over the call yourself (Gemini). Neither works when you're sitting in a lecture. You can glance at your laptop, but you can't talk.

---

<!-- slide 3 · layout: 16-timeline · header: HOW IT WORKS -->
# Pause, don't hang up.

1 **You set the goal** · "Move my doctor's appointment, before 3pm."
2 **It calls with your context** · Says it's an AI and that the call is transcribed.
3 **Unsure? It holds the line** · "Let me check with Alex, one moment."
4 **You get a ping** · They offered Thu 4pm. You said before 3pm. [Accept 4pm] [Ask for Fri]
5 **The call carries on** · One tap. Booked, with a log of what it shared.

> **Notes:** Here's the loop. You tell it the goal once, and it already knows your profile. It calls, and it's upfront that it's an AI and the call is transcribed. When the receptionist offers something that breaks your rules, it doesn't guess and it doesn't hang up. It says "one moment" and pings your laptop with the reason, not a score. You tap one button from your lecture and the call keeps going. If you don't answer in time, it only acts on a fallback you already approved, otherwise it ends politely and flags it for follow-up.

---

<!-- slide 4 · layout: 04-act-divider-dark · header: DEMO -->
# LIVE DEMO

Part II · "Let's take a call."

> **Notes:** Cue sheet. TODO(owner): fill in before rehearsal.
> - Driver at the laptop: TODO. Phone playing the business: TODO.
> - Scenario: TODO (e.g. book a table for 6 at 7pm; the "restaurant" offers 8pm to trigger the ping).
> - Clicks: chat home → pick template → review card → Start → live transcript → ping card → tap reply → result and "what was shared".
> - Say out loud when the ping arrives: "It's holding the line right now."
> - Backup if the call fails: TODO (recorded run, or the live site with fake data at nu-outbound-call-agent-frontend.vercel.app/live).

---

<!-- slide 5 · layout: 20-next-steps · header: WHAT'S NEXT -->
# Where it goes next

01 **Your calendar** · It checks your schedule and books into open slots.

02 **Take over by voice** · Jump into the call from your laptop mic when you want to.

03 **Your own number** · Calls show up as you, not us.

Try it: nu-outbound-call-agent-frontend.vercel.app

> **Notes:** That was one call. Next, three things. Calendar: it reads your schedule, so it can say "you have class then" before accepting. Voice takeover: for the moments you want to step in yourself. And caller ID from your own number, so businesses recognise you. Thanks. We're [NAME], and we'd love your questions.
