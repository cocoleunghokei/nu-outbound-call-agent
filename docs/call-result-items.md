# Call result items (asked vs. got)

2026-11-24, updated 2026-12-05 · Status: **built** (#100, #110, #124 to #132). This page is the design record; the contract and code named in section 4 are the source of truth. Touches PO-1, PO-2 (`docs/requirements.md`).

**Goal:** let the result page show, for each thing the user asked for, what the business actually agreed to, as a table:

| | Asked | Got |
|---|---|---|
| Cake | Mochi cake | Marshmallow cake. Mochi isn't available. |
| Pickup | Wed by 10:00 AM | Wed 12:00 PM. 10 AM wasn't possible. |
| Ice pack | Needs an ice pack | Ice pack, $3.00. They wouldn't waive the fee; the user approved. |
| Topper, candles, knife | Included | All included |

Design reference: `frontend/public/prototype/call-detail.html`. The result page (`frontend/src/result/CallResultView.tsx`) now shows the outcome, a **Next step** line (`follow_up`), this table, what was agreed, what was shared and the transcript. Clicking a row highlights its lines in the transcript. The decision rows and the open-items banner were removed (#124, #126).

## 1. What the page had before, and why it wasn't enough

Before #110, `GET /calls/{call_id}/result` (`backend/app/postcall/history.py`) returned:

| Field | Shape | Problem for a table |
|---|---|---|
| `details` | `date`, `time`, `confirmation_number`, `staff_name` | Only for booked, cancelled or rescheduled, and only date and time. Nothing for a cake type or a fee. |
| `open_items` | `string[]` | Free text. No label, no "asked", no way to tell a changed item from a to-do. |
| `decisions` | `situation`, `action`, `reason`, `field_key?`, `missed_preference?` | Written as they happen, not as a final answer. They don't say which brief item they concern. Several decisions can describe one change. |
| `shared_fields` | `field_key`, `state` | Unrelated. |

The brief (`brief.v1`) has what was asked (`task_vars`, `constraints`, `preferences`, `fallbacks`), but nothing connects it to what happened.

## 2. Design: `result_items` on `report_outcome`

One optional array on the existing `report_outcome` tool args (`contracts/tools/report_outcome.args.v1.json`). It is additive and optional, so it stayed `v1` and old calls keep working. The agent fills it once, at the end of the call, in the same place it already reports `open_items`.

```jsonc
"result_items": [
  {
    "ref":    { "kind": "preference", "index": 0 },   // which brief item this is about
    "label":  "Cake",                                  // 1-3 words, shown as the row name
    "got":    "Marshmallow cake",                      // what was agreed, plain words, max 80 chars
    "status": "changed",                               // as_asked | changed | not_met | extra
    "reason": "Mochi isn't available.",                // max 120 chars, stored, not shown on the page
    "approved_by": "user",                             // brief | user | none
    "cost_cents": null,                                // integer, only for money
    "business_said": "We have all of those except mochi. Is marshmallow okay?"  // their words, copied
  }
],
"follow_up": "Call to confirm the cake is nut-free."   // optional, max 200 chars
```

The agent can't see transcript line numbers, so it quotes the business's own words in `business_said` (the same approach as `rule_evidence` in `report_decision`). The server finds that quote in the transcript and turns it into `evidence`, the line numbers, in the API response. The contract is in `contracts/tools/report_outcome.args.v1.json`.

### Field rules

| Field | Rule |
|---|---|
| `ref.kind` | `task_var` (`key`), `constraint`, `preference` or `fallback` (`index` into the brief's array), or `extra` for a new cost or condition that belongs to no other row. `extra` has no `index`. A fee for something the brief asked for goes on that item's row, not on an `extra` row. |
| `label` | Written by the agent. |
| `asked` | **Not written by the agent.** The API fills it from the stored brief using `ref`, so the "Asked" column is always the user's own words. `null` for `extra`. |
| `got` | Written by the agent: what was agreed, not what was offered. |
| `status` | `as_asked`: it meets the brief, including details the brief left open and picked on the call, or a swap that still meets it. `changed`: it breaks the brief but the user or a fallback allowed it, or it now costs extra. `not_met`: not agreed, and the user must act. `extra`: a new cost or condition that belongs to no other row. On the page, a row that isn't `as_asked` is tinted and shows the asked text struck through. Open enum, like `outcome`: the UI shows an unknown value as `changed`. |
| `approved_by` | `brief`: the agent used a fallback or rule the user wrote. `user`: the user answered a ping. `none`: nobody approved it (should come with `not_met`). |
| `cost_cents` | Integer cents for a fee or price, otherwise `null`. The page shows it as "$3.00" on its row. There is no total. |
| `business_said` | The business's own words supporting the row, max 200 chars. Optional in the tool call. The server matches it to transcript lines; that match is the verification below. |
| `evidence` | **API only, never written by the agent.** `seq` values of the transcript lines the server matched. Powers "click a row to jump to the line". |
| Limits | At most 12 items. `label` and `got` are required. |

### Checks on the server (the same idea as `shown_details`)

The model's summary is a claim, so the backend verifies what it can before the page shows it, and drops or downgrades what it can't:

1. **`business_said`** must be found in one run of consecutive business lines of this call's transcript (never across an agent line), with case and punctuation ignored. Every quoted word must appear in order, with at most 3 other words between two of them, so a quote can leave out a stumble ("Is there... is marshmallow okay?") but not reorder or invent words. A quote of one word never counts. One exception: when the quote is empty or itself a plain yes ("Yes."), a plain-yes business line (only agreement words such as "yes", "it works", "all set" or "you're booked", optionally followed by thanks or a goodbye: "Yep. Thanks.") straight after an agent question counts (the agent's lines since the business last spoke are read as one turn, since speech-to-text often splits a question off its sentence), if the row's label is in that question or the sentence just before it (agent "I also need an ice pack. Can you include one?", business "Yes." backs the "Ice pack" row). If it is found, the matching `seq` values become `evidence`; if it isn't, `evidence` is empty. An item with no evidence left is unverified: shown marked if `as_asked`, or if `not_met` for a brief constraint or preference, otherwise hidden (see open question 2).
2. **`cost_cents`** must match an amount a business turn actually said (digits or words: `$3`, "three dollars"). Otherwise `cost_cents` is dropped and the row counts as unverified, because its `got` text carries the same amount.
3. **`status` against the brief's rules.** When the referenced item has `rules` (date and time rules in `brief-rule.v1`) and the agreed `details.date` or `details.time` break them, force `changed`, whatever the model said. In the example, "by 10 AM" is `latest: "10:00"` and the agreed time is 12:00, so the pickup row is `changed` even if the model had written `as_asked`.
4. **`approved_by: "user"`** requires that the user answered a ping or sent an instruction during the call. Otherwise it becomes `none`.
5. Items of a refused report are skipped, the same way `latest_report` already skips a refused `report_outcome`. The outcome job's downgrade (booked to needs_follow_up) does not hide rows, since they are checked on their own.

### API response

`GET /calls/{call_id}/result` has two fields for this, always present (`[]` and `null` when there are none), and the existing ones stay exactly as they are. Each row also has `verified` (false only for an unverified `as_asked` row, or a `not_met` row for a brief constraint or preference):

```jsonc
"result_items": [
  { "label": "Cake", "asked": "Mochi cake", "got": "Marshmallow cake",
    "status": "changed", "reason": "Mochi isn't available.",
    "approved_by": "user", "cost_cents": null, "evidence": [4, 5], "verified": true }
],
"follow_up": null
```

`follow_up` (string or null) says in one sentence what the user has to do, for example "Call to confirm the cake is nut-free." The `needs_follow_up` badge doesn't say this today, so users can't tell what the follow-up is. `null` means nothing is needed.

`open_items` is still returned but no longer shown (#124); `follow_up` shows as **Next step**.

## 3. The example call (coco resto, Nov 24)

```json
[
  { "label": "Cake", "asked": "Mochi cake", "got": "Marshmallow cake", "status": "changed",
    "reason": "Mochi isn't available.", "approved_by": "user", "cost_cents": null, "business_said": "…" },
  { "label": "Pickup", "asked": "Wed by 10:00 AM", "got": "Wed 12:00 PM", "status": "changed",
    "reason": "10 AM wasn't possible.", "approved_by": "brief", "cost_cents": null, "evidence": [11, 24] },
  { "label": "Ice pack", "asked": "Needs an ice pack", "got": "Ice pack, $3.00", "status": "changed",
    "reason": "They wouldn't waive the fee.", "approved_by": "user", "cost_cents": 300, "evidence": [13, 15, 17] },
  { "label": "Topper, candles, knife", "asked": "Included", "got": "All included", "status": "as_asked",
    "reason": null, "approved_by": "brief", "cost_cents": null, "evidence": [5] }
]
```

The `evidence` numbers are illustrative; the server fills them from `business_said`. The ice pack was in the brief, so its fee goes on its own row as `changed`, not on an `extra` row.

## 4. Where it is built

| Where | Change |
|---|---|
| `contracts/tools/report_outcome.args.v1.json` | **Done.** Added `result_items` and `follow_up`, examples and tests. Ran `make -C contracts gen`. |
| `backend/app/calls/prompt.py` | **Done.** A `<result_refs>` list numbers the brief's constraints, preferences and fallbacks from 0 (the fallbacks in the prompt are counted from 1) and lists the task variable keys, and the finishing steps tell the agent how to fill each field. |
| `backend/app/postcall/result_items.py`, `history.py` | **Done.** Join each item to the brief for `asked`, run the checks above, return `result_items` and `follow_up`. Unit tests in `tests/test_postcall_result_items.py`, one end-to-end test in `tests/test_postcall_history.py` (needs the local Supabase stack). |
| `backend/evals/postcall` | **Open.** Add a check that `status` and `got` agree with the transcript. |
| `frontend/src/result/` | **Done.** `items` and `followUp` on `CallResult`; `ResultItemsTable.tsx` renders the table when `items` is non-empty, and older calls fall back to the layout without it. |
| `docs/requirements.md` | **Open.** Extend PO-2 in Notion to name this (flagged at the top of the snapshot). |

## 5. Open questions

1. **Who fills it: decided, the agent, inside `report_outcome`.** It is already the final, gated answer, so no separate post-call job is needed.
2. **Unverified items.** An item is unverified when, the server can't find the agent's `business_said` words in any business turn, so no transcript line backs it. Example: the agent reports

   ```json
   { "label": "Delivery", "got": "Free delivery", "status": "changed",
     "reason": "They waived the fee.", "approved_by": "brief", "business_said": "Delivery is on us." }
   ```

   but nobody mentioned delivery in the 47-line call, so the quote matches no line and `evidence` is `[]`. The page can then:

   | Option | What the user sees | Trade-off |
   |---|---|---|
   | Hide it | Nothing. The row is gone. | Safest: no claim without proof. A real change might be missing from the table. |
   | Show it, marked | `Delivery  →  Free delivery` with a gray "Not found in transcript" tag, no jump link | Complete, and the user can judge. A wrong claim is still on screen. |

   **Decided:** an unverified item with `status` `as_asked` is shown with the gray "Not found in transcript" tag. An unverified item with `status` `changed` or `extra`, or a `not_met` item that is not one of the brief's constraints or preferences, is hidden, because a false claim of a change, a fee or a waived cost costs the user more. The server applies this rule before sending `result_items`, so the frontend never receives a hidden item. Add a test for each status.

   **Revised (2026-12-05):** an unverified `not_met` item for a constraint or preference of the brief is shown, with the gray "Not discussed on the call" tag. A business rarely says what it can't do: on the good resto call the agent asked for a window seat, the business answered only about the vegetarian options, and the hidden row made the request vanish from the page. The claim only tells the user to check; it never says they got something they didn't. Also, every constraint and preference of the brief now gets a row: one the agent left out, or whose row was hidden, is added by the server as `not_met`, labelled "Must-have" or "Nice to have", with `got` "Not confirmed on the call". Fallbacks are alternatives, not requests, and get no added row. None of this changes the call's outcome: a booked call stays booked.
3. **Total cost: decided, none.** Each cost shows on its own row. The product is US-only today, so USD is assumed.
4. **Separate data bug.** On the Nov 24 call the page said "Nothing was shared" although the agent said the name and phone number aloud. The page now hides the section when it is empty, so the symptom is gone, but it is unknown whether `shared_fields` records spoken disclosures (`run_shared_fields_job` in `backend/app/postcall/jobs.py`). Check it on a real call.
