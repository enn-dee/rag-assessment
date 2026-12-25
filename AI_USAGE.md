# AI_USAGE.md

How AI tools were used on TrustDesk, and what happened when the AI was wrong.

---

## Tools used

| Tool                                                 | Role                                                                                                                                                                          |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude (Anthropic API)                               | Primary AI coding assistant — walked through architecture decisions, scaffolded code, explained unfamiliar libraries, drafted documentation (including this file's structure) |
| AI-powered IDE helpers (Cursor / inline suggestions) | Autocomplete for boilerplate, quick renames, small refactors during the build                                                                                                 |
| SentenceTransformer + Groq LLM                       | The _product's_ own AI components — not development tools, but worth listing here since the assignment is about building an AI system                                         |

**What "using AI" looked like in practice.** Most sessions were: describe the next feature or bug → AI produces a first draft of a file or a diff → I read it line by line → I run it, see what breaks → I fix or ask again. Every line in the repo has been read, understood, and in many cases modified from what the AI first produced. The `SECURITY.md`, `HANDOVER.md`, and this file were drafted with AI assistance and then edited for accuracy.

**What AI was _not_ used for.** The actual debugging of subtle bugs (see "Where the AI got something wrong" below) — those were found by running the app, reading the output, and reasoning about why it was wrong. The AI is excellent at _writing_ code and _explaining_ concepts; it is not a substitute for observing your own system.

---

## Where AI was genuinely useful

- **Scaffolding** — new files with correct imports and structure. Saved many minutes per file.
- **Library idioms** — how to do cosine similarity in FAISS, how to structure a FastAPI endpoint, how `SentenceTransformer.encode(..., normalize_embeddings=True)` works. AI was faster than reading docs.
- **Test design** — proposing test cases I hadn't thought of (e.g. the boundary test at exactly the threshold `0.60` for confidence classification).
- **Explanation** — walking through files line by line was faster with an AI than reading source code of libraries. The explanations in the review-call-prep were all AI-drafted and verified against the actual code.
- **Writing boilerplate docs** — README structure, SECURITY.md section headings, the HANDOVER guide's tone. The _content_ is from my own work; the AI helped structure it.

## Where AI was **not** helpful — human judgment was required

- **Finding the leave-policy version bug** (see below). The AI designed the trust layer with me, but neither of us noticed the per-section vs per-document gap until I inspected the actual output.
- **Deciding the tradeoffs** — e.g. "narrow source threshold vs compound questions". AI can present options; deciding which way to go needs an opinion about what a _trust-first_ system should prioritise. The answer (accept partial answers, don't widen threshold) is a judgement call.
- **Reading the data** — the corpus problems (mixed date formats, PII in specific tickets, the injected line in `onboarding_guide.docx`) were found by running a script and looking at output, not by the AI guessing. The AI helped _design the inspection script_; I read the output.

---

## Where the AI got something wrong — and how I found and fixed it

### The bug: a confidently wrong leave answer

**What I asked the system** (through the chat UI, as a user would):

> _"maximum days of leave I can get?"_

**What it answered:**

> _Annual leave: 21 days (leave_policy_2026.pdf)_
> _Sick leave: 8 days (leave_policy_2024.pdf)_
> _Casual leave: 6 days (leave_policy_2024.pdf)_
> _Total: 35 days, or 45 with carry-forward._

**What was wrong:** the sick-leave number (8) and casual-leave number (6) are from **`leave_policy_2024.pdf`** — a policy that says itself it has been superseded by the 2026 version. The 2026 policy says 10 sick days, not 8. The correct answer, from the current policy alone, would be 21 + 10 + 6 = 37.

**Why it happened.**

The system's trust layer had a rule called `_is_version_pair` (in `pipeline/trust.py`): _if two retrieved chunks are the same section of two different years of the same document, the newer year wins._

That rule works when the retrieval returns **both** versions of the **same section** — e.g. both chunks for "1. Annual leave" (2026 and 2024). It picks 2026, and the 2024 chunk is discarded from the LLM's source list.

But when I asked _"maximum days of leave"_, the retrieval returned **three different sections from two different years**:

- `1. Annual leave` — 2026 (top score, 0.71)
- `2. Sick leave` — 2024 (secondary, ~0.60)
- `3. Casual leave` — 2024 (secondary, ~0.59)

The version rule was **section-scoped**. Three different sections from two years didn't trigger it. All three chunks went to the LLM. The LLM did exactly what it was told — quoted each chunk verbatim — and the result was a mathematically correct sum of three numbers, two of which came from a policy that no longer applies.

**The AI contribution to the bug:** I designed the trust layer with AI assistance. The AI proposed `_is_version_pair` as a _section-level_ rule because that was the obvious case to handle (and the case the tests exercised). Neither of us considered that a document-level supersession could mix sections. **The AI is very good at designing a solution that handles the cases you mention; it is much less reliable at anticipating cases you didn't mention.**

**How I found it.** By reading the `sources` field in the API response — the UI shows every source filename on every answer. The line:

```
sources:
  leave_policy_2026.pdf — 1. Annual leave
  leave_policy_2024.pdf — 2. Sick leave      ← this shouldn't be here
  leave_policy_2024.pdf — 3. Casual leave   ← this shouldn't be here
```

was visually wrong. Without that visibility — if the answer hadn't been shown with its sources — the bug would have been silent. **That's a lesson about trust-system design: making the sources visible is itself a debugging feature, not just a UX feature.**

**The fix.**

Moved version filtering from the trust layer (which sees chunks _after_ retrieval) to the **retriever** (which sees chunks _before_ the trust layer). The retriever now has a `_compute_superseded` function that scans filenames for the `*_YYYY.*` pattern and drops any file with a newer version of the same stem:

```python
# pipeline/retrieve.py
def _compute_superseded(files: set[str]) -> frozenset[str]:
    superseded = set()
    for f in files:
        m = re.match(r"^(.+)_(\d{4})(\.\w+)$", f)
        if not m:
            continue
        stem, year, ext = m.group(1), int(m.group(2)), m.group(3)
        for other in files:
            m2 = re.match(rf"^{re.escape(stem)}_(\d{{4}}){re.escape(ext)}$", other)
            if m2 and int(m2.group(1)) > year:
                superseded.add(f)
                break
    return frozenset(superseded)
```

The retriever also over-fetches (`k * 3`) so that after dropping superseded chunks, there are still `k` clean results to return.

**Side effect of the fix — a second lesson.** After excluding the 2024 chunks, the same question now answered:

> _"21 days of paid annual leave, credited at 1.75 days per month"_ (from `leave_policy_2026.pdf` § 1 only)

— narrower than before, because sick-leave and casual-leave chunks now scored below the source-inclusion threshold (`±0.10` from the top score). The system went from **confidently wrong** to **correct-but-partial**.

That's the correct direction of change. A system that says _"21 days"_ for annual leave and stops is honest; a system that says _"21 + 8 + 6 = 35"_ is confidently wrong. The brief's core requirement — _"if it is not sure, it must not guess"_ — is violated less by a partial answer than by a mixed-version answer. So I **accepted** the narrower behaviour and documented it in `README.md` under "Known limitations" rather than loosening the source threshold to make the answer "more complete". Widening the threshold was tried briefly and would have re-introduced the original bug by letting weaker-scoring chunks in.

**What this taught me (about using AI to build AI systems):**

1. **The AI was not hallucinating.** It quoted each retrieved chunk verbatim, exactly as the system prompt told it. The bug was in _which_ documents were retrieved — a retrieval/design problem, not a generation problem. **Tuning the LLM prompt would not have fixed it.**
2. **The AI's blind spot was architectural.** It was competent at writing the code I asked for, but it didn't anticipate the edge case (cross-section version mixing) that made the code incomplete. Testing with real questions is not optional — it's how you discover what the AI didn't think of.
3. **The human job is to read the output.** I caught this by _looking at_ the `sources` field. If I'd only looked at the answer text, it would have looked plausible. Trust systems need visible reasoning to be debuggable.

---

## A smaller example — assumptions that didn't hold

During the Docker phase, three separate failures happened that all shared the same shape:

1. **`uvicorn: executable file not found`** — I assumed `pip install uvicorn` on my host meant it was in `requirements.txt`. It wasn't. The AI (and I) had installed it ad-hoc, never wrote it to the file, and locally it worked because the venv already had it.
2. **`LocalEntryNotFoundError: … outgoing traffic has been disabled`** — `HF_HUB_OFFLINE=1` was set for the container, but the embedding model lived in the _host's_ cache, not the container's. The AI had assumed "cached on host = available in container", which is wrong by default.
3. **`Permission denied` reading `build/index.faiss`** — I added `:ro` to the mount without `:z`, and on Fedora with SELinux enforcing the non-root container user couldn't read the file even though host permissions looked fine.

Each of these is a **correct piece of code that fails because the environment assumptions were wrong** — and each was found by running the build, reading the error, and fixing the specific root cause. The AI's assistance on the _fix_ was accurate each time; the blind spot was in the _assumptions_ baked into the original instructions. **You have to run what you build, in the environment it will run in.** Reading `requirements.txt` and the Dockerfile before hitting `docker compose up` would have caught the first one; the other two required actually running.

For a project like this, that's the honest lesson: **AI accelerates writing the code; the human still owns verifying that the code does what was intended, in the environment it will run in.**

---

## Honest summary

- AI assistance was substantial for scaffolding, explanations, and documentation structure.
- Every line in the repo has been read, run, and understood by me. (The brief's rule: _"you own every line"_.)
- The most important bug in the project — the leave-policy version mixing — was found through observation (reading the sources output), not through the AI. The AI contributed to the design flaw as well as to the fix. **The bug is the strongest single piece of evidence that AI-written code needs human review.**
- The security-critical code (PII masking, restricted-action detection, admin auth, rate limiting) was designed with AI help and audited line by line — but the _tests_ (which are the strongest evidence it works) were also AI-drafted and validated by running them against real behaviour.
- I would not claim this project is "AI-free" — the brief explicitly encourages AI tools. The claim is: **AI-assisted, human-owned, and tested.**
