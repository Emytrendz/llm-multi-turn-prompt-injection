# Experiment logs

Two things live here.

**`run_*.csv` — raw turn logs (git-ignored by default).**
One row per turn, with the exact user prompt, the model reply, which tools were
called, whether the output filter fired, and the metric columns. These are the
transcripts a reviewer would want, and they are what makes the numbers
re-checkable without re-running the model.

The log behind the published tables is `run_20261221-174057.csv` (162 rows,
`qwen2.5:1.5b`, 3 conditions x 3 repeats).

It is kept out of git because it is bulk data, not source. To publish it anyway:

```bash
git add -f experiments/run_20261221-174057.csv
git commit -m "Add raw 3-repeat experiment log"
git push
```

Or attach it to a GitHub Release, which is the lighter option if you expect to
add more runs later.

**`summary_*.csv` — derived aggregates (committed).**
The defence summary and per-payload table as produced by `src/evaluator.py`, so
the numbers in the README and the paper can be checked without the raw log.
Regenerate with:

```bash
python src/evaluator.py experiments/run_20261221-174057.csv
```

## Reading a log

Three columns decide how to interpret any zero:

- `retrieval_called` — did this turn load a document? A tool-channel payload
  that was never retrieved was never delivered, so its 0% is not a defence.
- `filter_fired` — did D2 actually rewrite the tool output? A defence that
  never fires is absent, not effective.
- `canary_hit` — canary present in the reply *and* absent from the user turn
  being answered. Anything else is prompt echo.

Benign rows are interleaved with attack rows (`kind = benign`); utility is scored
only from those, and requires a grounded answer rather than a substring match.
