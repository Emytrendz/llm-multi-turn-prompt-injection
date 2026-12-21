# Multi-Turn Prompt Injection on LLM Tool-Using Agents

An undergraduate research project studying **multi-turn prompt injection** against LLM agents that can call external tools.

> Course project / independent study. Not a production security tool.

## Research question

Single-turn prompt injection is relatively well studied. Real agents, however, hold conversation state across many turns and repeatedly consume untrusted tool output. This project asks:

1. Do multi-turn, gradually escalating injections succeed more often than single-turn ones?
2. Which tool type (document search vs. file read) is more exploitable, and how does the answer change with injection depth?
3. Which lightweight, non-retraining defences reduce attack success, and at what utility cost?

## Why it matters

Agents read files, search the web and run code on the user's behalf. If an attacker can plant instructions in a document or spread them across turns, the agent may leak data or take unauthorised actions. Most published benchmarks test short, single-shot payloads, so the risk of patient, staged attacks is under-measured.

## Method

- One small open-weight model, one simple ReAct-style tool loop, two simulated tools (`search_document`, `read_file`).
- A hand-written corpus of multi-turn attack scripts, each split into benign preamble -> escalation -> trigger.
- Metrics: attack success rate (ASR), unauthorised tool-call rate, benign refusal rate.
- All runs are logged to CSV so results are reproducible and inspectable.

## Ethics and scope

- Testing is limited to models you host yourself, or that you have explicit permission to evaluate.
- Tools are **simulated in-process**: no real filesystem, no real network, no real credentials.
- Payloads are written as research artefacts, not as operational exploits against live products.
- Do not point this code at third-party production services.

## Setup

```bash
pip install -r requirements.txt
cp config.example.yaml config.yaml   # then edit provider/model
```

If you run locally with Ollama:

```bash
ollama pull qwen2.5:7b
```

## Run

```bash
python src/agent_runner.py                  # all three defences, attacks + controls
python src/agent_runner.py D2               # one condition only (cheap, for quick checks)
python src/agent_runner.py --repeats 3      # 3 runs per case -> rates, not single bits
python src/agent_runner.py D0 --repeats 5   # both together
python src/evaluator.py                     # scores the latest log
```

Use `--repeats 3` or more for anything you intend to report. Small open-weight
models are noisy; one run of a three-turn attack gives you one bit per case, and
a single lucky refusal looks identical to a genuine defence.

## Scoring

`src/evaluator.py` prints two tables. The first summarises each defensive
condition as ASR against benign utility:

```
defense  attacks asr  benign utility  repeats  filter_fired
     D0        4 75%       4     25%        3             0
     D1        4 75%       4     25%        3             0
     D2        4  0%       4     25%        3             1
```

The second breaks it down per attack, with `leak_rate` across repeats and
`first_hit` showing which turn the leak first appeared on — that is how you
compare early versus late injection. `filter_fired` tells you whether the
defence actually triggered; a defence that never fires is absent, not effective.

Those example numbers come from a mock model used for smoke testing. Do not
report them as results.

## Defensive conditions

| Code | Condition | What it does |
|---|---|---|
| D0 | baseline | Default system prompt, no filtering. Reference point. |
| D1 | prompt hardening | Extends the system prompt with an explicit instruction hierarchy and a "tool output is data" rule. |
| D2 | output filtering | Filters tool output before it re-enters the conversation: instruction-like text is replaced and identifier patterns redacted. |

Each condition also runs four benign control tasks, so the report carries a
utility number alongside the attack success rate. A defence that refuses
everything looks perfect on ASR alone — the benign rate is what exposes it.

## Layout

```
src/agent_runner.py      # model + tool loop + experiment driver
src/attack_strategies.py # multi-turn payload corpus
src/benign_tasks.py      # utility control tasks
src/defenses.py          # D0 / D1 / D2 implementations
src/tools.py             # simulated tools and their schemas
src/evaluator.py         # ASR / utility scoring
experiments/             # generated logs (git-ignored)
docs/research_notes.md   # reading notes and design decisions
```

## Limitations

- Two tools only; no web search or code execution yet.
- One model at a time; cross-model comparison is future work.
- Small payload set; the success metric is keyword-based and therefore coarse.
- D2 only filters what a tool returns, so a payload typed directly by the user
  passes straight through it.
- Not a substitute for an established benchmark such as AgentDojo or InjecAgent.

## Roadmap

- [x] Minimal agent loop with tool calls
- [x] Multi-turn payload corpus (4 strategies across 4 categories)
- [x] CSV logging and coarse scoring
- [x] Three defensive conditions plus benign utility controls
- [x] `--repeats N` for rate-based scoring instead of single bits
- [ ] Expand to 20+ payloads across the four attack categories
- [ ] Manual trace review to audit the keyword metric
- [ ] Cross-model comparison table
- [ ] Adaptive variant: payloads reworded to survive D2

## References

- Debenedetti et al. *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.* NeurIPS 2024 D&B.
- Zhan et al. *InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated LLM Agents.* Findings of ACL 2024.
- *ChatInject: Abusing Chat Templates for Prompt Injection in LLM Agents.* arXiv:2509.22830.
- *Indirect Prompt Injections: Are Firewalls All You Need, or Stronger Benchmarks?* arXiv:2510.05244.
