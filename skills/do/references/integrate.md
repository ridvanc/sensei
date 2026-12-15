# Integrate

Several agents worked in parallel worktrees on one feature. Each branch is green on its own; the risk is in how they fit together.

## 1. Collect

- `git worktree list` and the branches the user names. For each: `git log --oneline <base>..<branch>`, `git diff --stat <base>...<branch>`, and the `Sensei-Verified` trailers of its commits. A branch with skipped or ungated commits gets a closer look.
- Read each branch's task card (`.sensei/now/<branch>.md` in its worktree) if it exists.

## 2. Overlap

Before merging anything, find where the branches touch the same things:

- the same files (`git diff --name-only` per branch, intersected);
- the same contracts: an endpoint, DTO, DB table or migration, event, shared component or config key changed by one branch and used by another;
- two migrations with the same number or touching the same table;
- duplicated helpers: two branches adding the same utility under different names.

Show this as a short table: overlap, branches, risk, proposed resolution. Ask before resolving anything that is a design choice.

## 3. Merge in order

- Order: the branch others depend on first (contracts, migrations, shared code), then the rest.
- Merge into an integration branch, never straight into main: `git switch -c integrate/<feature> <base>`, then `git merge --no-ff <branch>` one at a time.
- After each merge: resolve conflicts by intent (read both task cards), then let the fast tests run before the next merge.
- Remove duplicates found in step 2 once everything is in.

## 4. Check the whole

- Full test (`commands.test`) and other configured commands.
- For UI: look at the screens the branches touched together (craft's look step).
- Then `/sensei:ship` on the integration branch. The commit gate counts the integration as one large change, so it gets the verifier and a full review.
