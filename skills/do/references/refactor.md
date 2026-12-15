# Refactor

Change structure, keep behavior. The risk is a silent behavior change, so behavior is pinned first and checked after every step.

## 1. Pin behavior

- List what the code does today, from the outside: inputs, outputs, side effects (DB writes, events, emails, logs others parse), errors thrown.
- Find the tests that cover it. If they do not cover the listed behavior, write characterization tests first: call the code as it is, assert what it returns today, including odd results. Name them `…_current_behavior` so nobody mistakes them for a spec.
- Get them green and commit them on their own (`test: pin <area> before refactor`). That commit is the baseline.

## 2. Plan small steps

Write the task card. Then a plan of steps, each one a mechanical move that keeps the tests green: extract method or class, move, rename, inline, split a file, replace a conditional with polymorphism. No behavior change and no "while I'm here" fixes; list those under "later".

Show the plan before starting when it has more than three steps.

## 3. Step, test, repeat

- One step at a time; the verify gate runs the fast tests at the end of each turn, so keep turns to one step.
- Public contracts (API shapes, DB schema, message formats, config keys) stay the same unless the user agreed otherwise.
- If a characterization test goes red, the step changed behavior: undo it and take a smaller step.

## 4. Close

- The diff of the tests from step 1 is empty, apart from new tests.
- Callers changed only by mechanical moves (search for them).
- `/sensei:ship`. For a large refactor, ship's verifier tries the edges.
