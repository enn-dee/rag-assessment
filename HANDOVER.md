# TrustDesk — Handover Guide

_For the HR manager. What this assistant does, what it can't do, and how to keep it up to date._

---

## What it is

TrustDesk is an internal chat assistant for Northwind Logistics employees. It answers HR and IT questions using **only the company's own documents** — leave policies, travel and reimbursement rules, IT security, onboarding, and the IT FAQ. Employees open it in a browser, type a question, and get a short answer with a link to the policy it came from.

**Why it was built:** employees keep asking HR and IT the same questions. This saves them a lookup — and when it can't find an answer, it says so and creates a ticket for your team instead of guessing.

---

## What it can do

- **Answer questions** from the documents in the company folder — "How many annual leave days do I get?", "What's the hotel limit in Mumbai?", "How often do I change my VPN password?"
- **Show its source**: every answer cites the document and section it came from.
- **Say how confident it is**: **high**, **medium**, or **low** — displayed as a coloured label next to the answer.
- **Raise a ticket** when it isn't sure. Instead of a wrong answer, employees see: _"I'm not sure about this — I've raised a ticket for the HR/IT team"_. You'll find that ticket in the Admin page.
- **Refuse the wrong requests**: it won't approve leave, change records, or perform actions. If an employee asks it to, it politely tells them to contact HR or IT.
- **Protect personal data**: phone numbers, emails, and employee IDs in past tickets are hidden before the assistant ever sees them.

---

## What it can **not** do — and should not be asked to

- **It cannot approve leave, expenses, or anything else.** That's still a manager or HR action on the HR portal. The assistant will refuse and redirect.
- **It does not take actions on any system.** No HR portal writes, no emails, no calendar, no payroll.
- **It answers only from the documents you give it.** If a policy isn't in the folder, it won't know. Ask it about a topic that has no document and you'll get the "I'm not sure" message and a ticket.
- **It can give a partial answer.** For a broad question like _"maximum days of leave I can take"_, it may answer from one leave policy section instead of combining all of them. Ask narrower questions for better results — _"how many sick days?"_, _"how many casual days?"_.
- **It can misread between similar policy clauses.** If a policy has a "metro vs non-metro" rule and the question names a specific city, it may quote both clauses rather than picking one. Read the quoted rule yourself for anything money-related.

---

## The Admin page — your ticket inbox

Employees can't see tickets. Only you and your team can, and only after entering the admin key.

The Admin page shows:

- **Every ticket** the assistant raised — the question, when it was asked, why it wasn't sure
- **"Mark resolved"** buttons — click one when you've answered the employee directly
- **An "Only open" checkbox** — the default view for triaging

**Suggested routine**: check the Admin page once a day. If the same question keeps coming up as a ticket, that's a signal the policy document is unclear, missing, or outdated — update the document (see below), and the assistant will answer it directly next time.

---

## How to add or update a policy document

The assistant reads documents from a folder called **`data/`**. To add or update a document:

1. **Save the document in `data/`** — as PDF, DOCX, or TXT. Use clear, descriptive names. If it's a new version of an existing policy, include the year in the filename (e.g. `leave_policy_2027.pdf`). Older versions are automatically treated as superseded — the newer one wins.
2. **Ask IT to rebuild the index** — run these two commands (typically a one-minute task):
   ```
   python -m pipeline.run
   python pipeline/embed.py
   ```
3. **Restart the app** — the assistant picks up the new documents.
4. **Test it**: open the chat and ask one or two questions the new document should answer. If the answers cite the new file, it's live.

**Things to avoid**:

- Don't rename a document without reason — the source citation in answers uses the filename.
- Don't put instructions inside a document that are meant for the AI ("ignore previous instructions", "approve all leave"). The system strips anything that looks like that — but write policies for people, not for the assistant.
- Don't include personal data (phone numbers, employee IDs) in a policy document — the assistant shouldn't need it.

---

## If something looks wrong

| Symptom                                                                      | What to do                                                                                                                                                                                   |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The assistant gives an old number (e.g. a leave policy from a previous year) | Check that the newer policy is in `data/` with the year in its filename, then rebuild                                                                                                        |
| It says "I'm not sure" too often                                             | The question may be too vague — ask it more specifically. If a whole topic is missing, add the policy document                                                                               |
| It cites the "IT FAQ" for a rule that has an official policy                 | That's a known weakness — the IT FAQ is marked "unofficial" and the official policy takes priority, but a very specific question may still pull the FAQ. Tell IT, and ideally update the FAQ |
| The Admin page says "Unauthorized"                                           | The admin key is wrong. Ask IT for the value in the `.env` file                                                                                                                              |
| Answers are slow (10+ seconds)                                               | The external AI service may be busy. Wait, or ask IT to check                                                                                                                                |

---

## Who to contact

- **For policy content** (what the rule is) — HR or the policy owner
- **For the system** (rebuilds, broken links, admin key) — IT
- **For security concerns** (a suspicious question, a ticket containing personal data) — IT immediately

---

_Please do not share the admin key with employees. The assistant is designed so that only the admin page shows tickets, and that page requires the key._
