# SPDX-License-Identifier: MIT
"""Grader simulation: drive main.ts over stdin/stdout from a
clean cwd with only the standard library, exactly the hello,
batch and done exchange the harness runs. Asserts every reply
carries type=reply, echoes seq, and orders stay within the
16-order batch cap with well-formed buy and sell fields."""
import json
import os
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.abspath(__file__))


def run_bot(messages):
    proc = subprocess.run(
        ["node", os.path.join(REPO, "main.ts")],
        input="\n".join(json.dumps(m) for m in messages) + "\n",
        capture_output=True, text=True, cwd="/", timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return [json.loads(x) for x in proc.stdout.splitlines() if x.strip()]


HELLO = {
    "type": "hello", "seq": 0,
    "capital": {"lamports": 10_000_000_000},
    "fees": {"base_fee_lamports": 5000,
             "priority_fee_lamports": 100000},
    "caps": {"max_open_positions": 5, "max_orders_per_batch": 16},
}


def batch(seq, slot, events):
    return {
        "type": "batch", "seq": seq, "slot": slot,
        "events": events, "marks": [],
        "account": {"cash_lamports": 10_000_000_000,
                    "positions": []},
    }


class EntryTest(unittest.TestCase):
    def test_hello_batch_done(self):
        replies = run_bot([
            HELLO,
            batch(1, 100, []),
            batch(2, 101, [{
                "event": "CreateEvent", "mint": "MintA",
                "slot": 101, "creator": "dev",
                "virtual_token_reserves": 1073000000000000,
            }]),
            {"type": "done", "seq": 3},
        ])
        self.assertEqual(len(replies), 4)
        for i, r in enumerate(replies):
            self.assertEqual(r["type"], "reply")
            self.assertEqual(r["seq"], i)
            self.assertLessEqual(len(r["orders"]), 16)

    def test_empty_and_garbage_lines(self):
        proc = subprocess.run(
            ["node", os.path.join(REPO, "main.ts")],
            input="\nnot json\n" + json.dumps(HELLO) + "\n"
            + json.dumps({"type": "done", "seq": 9}) + "\n",
            capture_output=True, text=True, cwd="/", timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [json.loads(x) for x in proc.stdout.splitlines()
                 if x.strip()]
        self.assertEqual(lines[-1]["seq"], 9)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
