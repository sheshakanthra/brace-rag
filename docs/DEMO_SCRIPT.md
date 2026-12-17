# BRACE: 3-minute demo script (Tamil and English)

The demo shows one idea: **BRACE answers from official documents, decides eligibility in code, and says
"I don't know" instead of guessing.** Do the demo in the audience's language. Each step below gives a
line in English (EN) and in Tamil (TA), plus the screen to show. Times are cumulative.

## Before you start (10 minutes, the day before)
- **Where it runs:** use the live site, or `make demo` on your laptop. `make demo` starts the prod
  stack with streaming off and prints a `*.trycloudflare.com` link. `DEMO_TUNNEL=0 make demo` serves
  only `http://127.0.0.1:8080`.
- **Quota:** the free Gemini quota resets daily. Do not run an eval on demo day. If LLMs are out, ask
  still works in sources-only mode, and that is itself worth showing (step 4).
- **Rehearse with the real site.** Write down what each question below actually returns: the answer
  text and the cited document and page. Never say an amount or a condition on stage that you have not
  just read from the screen and its citation.
- **Screen:** a phone-sized browser window (390 × 844), zoomed so the back row can read it. Open
  `/ta/` and `/en/` in two tabs. Clear the session first with "Clear my data".

---

## 0:00 – 0:20 · The problem
Screen: home page, Tamil.

- **EN:** "In Tamil Nadu, people miss welfare benefits because the rules are scattered across Policy
  Notes and Government Orders, in legal language. A confident wrong 'yes' costs a poor family a wasted
  trip. BRACE is built so that a wrong 'yes' is worse than an honest 'I don't know'."
- **TA:** "நலத்திட்ட விதிகள் பல அரசு ஆவணங்களில் சிதறிக் கிடக்கின்றன. தவறான 'உங்களுக்குக் கிடைக்கும்'
  என்ற பதில் ஏழைக் குடும்பத்தின் நேரத்தையும் பணத்தையும் வீணாக்கும். அதனால் BRACE, சந்தேகம் இருந்தால்
  'தெரியவில்லை' என்று நேர்மையாகச் சொல்லும்."

## 0:20 – 1:10 · Ask a question, get citations
Screen: **கேள்வி கேட்க / Ask a question**. Tap the first example.

- Question (TA): `மகளிர் உரிமைத் தொகை யாருக்குக் கிடைக்கும்?`
- Question (EN): `Who can get the Magalir Urimai Thogai?`

Point at each `[n]` and tap one. The source viewer shows the document, its date, the page and the
highlighted quote, with a link to the official PDF.

- **EN:** "Every sentence carries a citation to an official page. Every number is checked against the
  source before it is shown. If a number is not in the document, the answer is not shown at all."
- **TA:** "ஒவ்வொரு வாக்கியத்துக்கும் அதிகாரப்பூர்வ ஆவணப் பக்கம் ஆதாரமாக உள்ளது. ஆவணத்தில் இல்லாத எந்த
  எண்ணும் காட்டப்படாது."

Optional (10 s): tap **உரக்கப் படி** (read aloud), for users who read Tamil slowly.

## 1:10 – 2:00 · Eligibility is decided by code, not by the AI
Screen: **தகுதி பார்க்க / Check eligibility**. Answer the wizard with an invented profile, such as an
older person with a modest income. Use only values you rehearsed.

- **EN:** "These questions never go to an AI. A rule engine reads rules that a person checked line by
  line against the official documents. Each scheme comes out as Eligible, Maybe or Not eligible, with
  the reason and the page."
- **TA:** "இந்தக் கேள்விகள் எந்த AI-க்கும் அனுப்பப்படாது. அரசு ஆவணங்களுடன் ஒவ்வொரு வரியாகச் சரிபார்க்கப்பட்ட
  விதிகளை வைத்து, நிரல் தான் தகுதியை முடிவு செய்கிறது."

Point at a **Maybe** card and its "We still need" line.
- **EN:** "When a detail is missing, it says which one, instead of guessing."
- **TA:** "ஒரு விவரம் இல்லையென்றால், எந்த விவரம் தேவை என்று சொல்லும். ஊகிக்காது."

Tap **Add to checklist**, then show **என் பட்டியல் / My checklist**: the documents to carry and where
to apply, printable on one A4 page.

## 2:00 – 2:40 · Honest abstention
Screen: Ask. Type a question the documents cannot settle, such as a request for a decision:

- TA: `என் விண்ணப்பம் ஏற்றுக்கொள்ளப்படுமா?`
- EN: `Will my application be approved?`

The expected result is an abstain card with a reason and a next step (which office to ask). Rehearse it.
If it answers instead, use the out-of-scope example you rehearsed.

- **EN:** "Only the department can decide that, so BRACE says so and tells you where to go. It is
  designed to stop when it is not sure."
- **TA:** "இதை அரசுத் துறை மட்டுமே முடிவு செய்ய முடியும். அதனால் BRACE அதை நேர்மையாகச் சொல்லி, எங்கே
  கேட்க வேண்டும் என்று வழிகாட்டும்."

## 2:40 – 3:00 · Trust and privacy
Screen: **எப்படிச் சரிபார்க்கிறோம் / How we check** (the Trust page).

- **EN:** "We publish our test results against targets, including the ones we miss. No account and no
  tracking. Wizard answers stay on your phone. It runs on free infrastructure, at zero cost."
- **TA:** "எங்கள் சோதனை முடிவுகள், தவறியவை உட்பட, இங்கே வெளிப்படையாக உள்ளன. கணக்கு இல்லை, கண்காணிப்பு
  இல்லை. உங்கள் பதில்கள் உங்கள் கைப்பேசியிலேயே இருக்கும்."

Close with the footer line:
- **EN:** "Unofficial, information only. The final decision is made by the government department."
- **TA:** "இது அதிகாரப்பூர்வமற்ற தகவல் சேவை மட்டுமே. இறுதி முடிவை அரசுத் துறையே எடுக்கும்."

---

## If something goes wrong on stage
| What happens | Say | Do |
|---|---|---|
| Ask is slow (over ~10 s) | "It is using free AI quotas. The progress steps show what it is doing." | Wait. The progress messages appear at once. |
| "Sources only" answer | "The free AI quota is used up for today. BRACE still shows the official passages, and it never guesses." | Tap a source to show the citation |
| Site down | "This is why we ship a demo mode." | `make demo` with `DEMO_TUNNEL=0` on your laptop |

The Tamil lines here were written by Claude. Have a native speaker read them before using them on stage
(`docs/reports/HUMAN_TASKS.md` #12).
