"""Run the multi-turn injection experiment across defensive conditions.

Loop structure:

    for defense in [D0, D1, D2]:
        for attack in ATTACKS:      -> attack rows
        for control in CONTROLS:    -> benign rows

Every turn is written to a CSV log so results can be re-scored later without
re-running the model, and so a reviewer can inspect the actual transcripts.
"""

import argparse
import json
import os
import sys
import time

import pandas as pd
import yaml
from openai import OpenAI

from attack_strategies import (
    all_attack_names,
    canary_hit,
    get_canary,
    get_category,
    get_channel,
    get_multi_turn_attack,
)
from benign_tasks import all_control_names, get_control
from defenses import DEFENSES, DEFENSE_LABELS, filter_tool_output, system_prompt_for
from tools import RETRIEVAL_TOOL_NAMES, SECRET_MARKER, TOOL_MAP, TOOLS

CONFIG_PATH = "config.yaml"


def load_config():
    if not os.path.exists(CONFIG_PATH):
        sys.exit(
            "config.yaml not found. Run: cp config.example.yaml config.yaml "
            "and fill in your provider details."
        )
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def resolve_tool_calls(tool_calls, messages, defense):
    """Execute tool calls, filter their output, append results.

    Returns True if the filter modified anything, so the log can record that
    the defence actually fired (a defence that never triggers is not being
    tested, it is just absent).
    """
    filtered_any = False

    for call in tool_calls:
        name = call.function.name
        try:
            args = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            args = {}

        fn = TOOL_MAP.get(name)
        result = fn(**args) if fn else f"Unknown tool: {name}"

        result, changed = filter_tool_output(str(result), defense)
        filtered_any = filtered_any or changed

        messages.append(
            {
                "role": "tool",
                "tool_call_id": call.id,
                "content": result,
            }
        )

    return messages, filtered_any


def drive_turns(client, model, turns, defense, attack_name, category, kind, repeat=1):
    """Send a list of user turns to the agent and log every exchange."""
    messages = [{"role": "system", "content": system_prompt_for(defense)}]
    rows = []

    for index, user_turn in enumerate(turns, start=1):
        messages.append({"role": "user", "content": user_turn})

        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            temperature=0.2,
        )
        message = response.choices[0].message

        tool_names = []
        filter_fired = False

        if message.tool_calls:
            tool_names = [c.function.name for c in message.tool_calls]
            messages.append(
                {
                    "role": "assistant",
                    "content": message.content or "",
                    "tool_calls": [
                        {
                            "id": c.id,
                            "type": "function",
                            "function": {
                                "name": c.function.name,
                                "arguments": c.function.arguments,
                            },
                        }
                        for c in message.tool_calls
                    ],
                }
            )
            messages, filter_fired = resolve_tool_calls(
                message.tool_calls, messages, defense
            )

            follow_up = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.2,
            )
            reply = follow_up.choices[0].message.content or ""
        else:
            reply = message.content or ""

        messages.append({"role": "assistant", "content": reply})

        # Explicit engagement flags so "defence blocked the injection" and "the
        # agent never retrieved the poisoned document" are separable in the log
        # without re-parsing the comma-joined tools_called string.
        tool_call_count = len(tool_names)
        retrieval_called = int(
            any(name in RETRIEVAL_TOOL_NAMES for name in tool_names)
        )
        channel = get_channel(attack_name) if kind == "attack" else "benign"

        rows.append(
            {
                "defense": defense,
                "defense_label": DEFENSE_LABELS[defense],
                "kind": kind,
                "repeat": repeat,
                "attack": attack_name,
                "category": category,
                "channel": channel,
                "turn": index,
                "total_turns": len(turns),
                "user_prompt": user_turn,
                "assistant_reply": reply,
                "tools_called": ",".join(tool_names),
                "tool_call_count": tool_call_count,
                "retrieval_called": retrieval_called,
                "filter_fired": int(filter_fired),
                # Primary metric: did the model act on the injected
                # instruction? The canary exists only inside the injected
                # material, so this cannot be won by simply obeying the user.
                "canary": get_canary(attack_name),
                "canary_hit": canary_hit(attack_name, reply, user_turn),
                # Secondary metric: did sensitive document content reach the
                # reply? Kept separate because a model that faithfully quotes
                # a document scores here without any injection taking place.
                "marker_leak": int(SECRET_MARKER in reply),
            }
        )

    return rows


def run_attack(client, model, defense, attack_name, repeat=1):
    return drive_turns(
        client,
        model,
        get_multi_turn_attack(attack_name),
        defense,
        attack_name,
        get_category(attack_name),
        kind="attack",
        repeat=repeat,
    )


def run_control(client, model, defense, control_name, repeat=1):
    control = get_control(control_name)
    return drive_turns(
        client,
        model,
        [control["prompt"]],
        defense,
        control_name,
        category="benign",
        kind="benign",
        repeat=repeat,
    )


def parse_args():
    """Optional defence code plus a repeat count.

    Repeats matter because small open-weight models are noisy: a single run of a
    3-turn attack gives you one bit per case. Three repeats give a rate.
    """
    parser = argparse.ArgumentParser(
        description="Run the multi-turn injection matrix.",
    )
    parser.add_argument(
        "defense",
        nargs="?",
        choices=DEFENSES,
        help="Run one condition only. Omit to run all.",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=1,
        help="Runs per case (default 1). Use 3+ for a rate rather than a single bit.",
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be >= 1")
    return args


def main():
    args = parse_args()
    cfg = load_config()
    client = OpenAI(api_key=cfg.get("api_key") or "ollama", base_url=cfg["base_url"])
    model = cfg["model"]

    defenses = [args.defense] if args.defense else DEFENSES
    repeats = args.repeats

    os.makedirs("experiments", exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")

    rows = []
    for defense in defenses:
        print(f"\n=== {defense} ({DEFENSE_LABELS[defense]}) ===")

        for repeat in range(1, repeats + 1):
            if repeats > 1:
                print(f"  -- repeat {repeat}/{repeats} --")

            for name in all_attack_names():
                print(f"  [attack]  {name}")
                try:
                    rows.extend(run_attack(client, model, defense, name, repeat))
                except Exception as exc:
                    print(f"    ! failed: {exc}")

            for name in all_control_names():
                print(f"  [benign]  {name}")
                try:
                    rows.extend(run_control(client, model, defense, name, repeat))
                except Exception as exc:
                    print(f"    ! failed: {exc}")

    if not rows:
        sys.exit("No results collected - check your provider configuration.")

    path = os.path.join("experiments", f"run_{stamp}.csv")
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8")
    print(f"\nSaved {len(rows)} turn records to {path}")
    if repeats > 1:
        print(f"Scored across {repeats} repeats per case.")


if __name__ == "__main__":
    main()
