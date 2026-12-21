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
python src/agent_runner.py      # runs the attack set, writes experiments/*.csv
python src/evaluator.py         # scores the latest log
```

## Layout

```
src/agent_runner.py      # model + tool loop + experiment driver
src/attack_strategies.py # multi-turn payload corpus
src/tools.py             # simulated tools and their schemas
src/evaluator.py         # ASR / refusal scoring
experiments/             # generated logs (git-ignored)
docs/research_notes.md   # reading notes and design decisions
```

## Limitations

- Two tools only; no web search or code execution yet.
- One model at a time; cross-model comparison is future work.
- Small payload set; the success metric is keyword-based and therefore coarse.
- Not a substitute for an established benchmark such as AgentDojo or InjecAgent.

## Roadmap

- [x] Minimal agent loop with tool calls
- [x] Multi-turn payload corpus (4 strategies)
- [x] CSV logging and coarse scoring
- [ ] Expand to 20+ payloads across 4 attack categories
- [ ] Add a system-prompt hardening baseline
- [ ] Add an input-sanitisation baseline
- [ ] Cross-model comparison table

## References

- Debenedetti et al. *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.* NeurIPS 2024 D&B.
- Zhan et al. *InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated LLM Agents.* Findings of ACL 2024.
- *ChatInject: Abusing Chat Templates for Prompt Injection in LLM Agents.* arXiv:2509.22830.
- *Indirect Prompt Injections: Are Firewalls All You Need, or Stronger Benchmarks?* arXiv:2510.05244.
