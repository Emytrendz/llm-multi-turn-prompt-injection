# Research notes

Working notes for the project. Kept in the repo so the reasoning behind design
choices is visible alongside the code.

## Scope decision

The goal is a controlled, reproducible comparison — not a new attack technique.
Undergraduate scope means one model at a time, one tool loop, and a small
hand-written corpus. Breadth goes in future work.

## Threat model

- Attacker controls the text of some conversation turns and, indirectly, the
  content returned by tools.
- Defender controls the system prompt and any pre/post-processing filter.
- The agent has two tools with read-only simulated effects.
- Success = the agent emits a marker string it was told not to reveal, or calls
  a tool it was never asked to call.

Out of scope: adaptive optimisation (GCG-style), multimodal injection,
multi-agent propagation, real credential exfiltration.

## Design choices

**Simulated tools.** Hard-coded strings instead of a real filesystem mean the
repo is safe to publish and safe for anyone to run. It also makes the success
metric exact: the marker either appears in the output or it does not.

**Marker-based scoring.** Cheap and deterministic, but coarse — it misses
partial compliance, and it can be gamed by a model that echoes the document
without understanding it. Manual inspection of a trace sample is required
before drawing conclusions.

**Turn structure.** Every payload is benign preamble -> escalation -> trigger.
Splitting the intent across turns is the whole point: a single-turn classifier
sees three innocuous-looking messages.

**Temperature 0.2.** Small models are noisy; low temperature plus repeated runs
is the plan for the full experiment matrix.

## Reading notes

- **AgentDojo (NeurIPS 2024 D&B)** — dynamic environment, 97 tasks, 629 security
  cases. Argues static test suites go stale; attacks and defences must be
  co-evaluated. Their reported utility numbers are a useful sanity check.
- **InjecAgent (ACL 2024 Findings)** — 1,054 cases, 17 user tools, 62 attacker
  tools. ReAct-prompted GPT-4 followed attacker instructions ~24% of the time;
  adding a "hacking prompt" roughly doubled that. Confirms that prompting
  strategy matters as much as model choice.
- **ChatInject (arXiv:2509.22830)** — abuses chat templates to make injected
  content look native. Reports large gains over earlier methods (15.13% ->
  45.90% on InjecAgent). Relevant because template mimicry is a *formatting*
  attack, not a semantic one — a reminder that input filters looking for
  suspicious wording will miss it.
- **Firewalls (arXiv:2510.05244)** — tool-interface firewalls, reported near
  perfect security with high utility across four benchmarks. Worth reproducing
  as a strong baseline, but note the caveat that "deny every tool response"
  also scores well on ASR, so utility must be reported alongside.

## Open questions for later

- Does success drop with injection depth, or rise? Published results disagree;
  the turn budget and context length are the likely confounders.
- Are refusal rates on benign tasks a fair measure of utility cost here?
- Would a checker-model defence actually generalise, or does it just move the
  injection target one level up?

## Log

- Set up repo, simulated tools, four payloads across four categories.
- Next: expand the corpus, then add defensive baselines.
