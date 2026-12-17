# Security policy

BRACE is a free, unofficial information service. It holds no accounts, payments or application data,
but people type personal details into it, so we take security reports seriously.

## Supported versions
Only the latest release on `main` (v1.0.0 and later) gets fixes.

## Reporting a vulnerability
**Please do not open a public issue for a vulnerability.**

Use GitHub's private reporting instead: the repository → **Security → Report a vulnerability**. Include:
- what you found and where (URL, endpoint or file);
- steps to reproduce, with a minimal request or payload;
- the impact as you see it.

Please do not include anyone's real personal data in a report. Use made-up values.

What to expect: this is a volunteer project, so we aim to acknowledge a report within 7 days and to
share a fix plan within 30 days. We will credit you in the changelog unless you would rather not be
named.

## In scope
- The API (`/api/v1/...`) and the static site served by the production deployment.
- **Verdict integrity:** any input that makes the system show an eligibility verdict that did not come
  from the rule engine. That includes prompt injection through a question or a document, and getting
  past the verdict-lock guard.
- **Grounding bypasses:** a number or a factual claim shown without a supporting citation.
- **Privacy:**
  - personal details reaching logs, the database or an LLM provider despite the scrubber;
  - wizard answers leaving the browser.
- XSS, CSP bypasses, header misconfiguration, and request smuggling through Caddy.
- Secrets or credentials in the repository or its history.

## Out of scope
- Rate-limit or free-quota exhaustion by volume (denial of service). We degrade to sources-only by
  design. Please do not load-test the live site.
- Wrong scheme information that matches the official source. Report it as a normal issue, with the
  official document that contradicts it.
- Problems in the government websites we link to.
- Social engineering, and physical attacks on the host.

## Safe harbour
Good-faith research is welcome if it:
- stays within the scope above;
- avoids privacy violations and service disruption;
- does not touch other people's data;
- gives us reasonable time to fix the issue before you disclose it.

We will not pursue such research.

Design notes on the controls are in [`docs/09-SECURITY-PRIVACY.md`](docs/09-SECURITY-PRIVACY.md).
