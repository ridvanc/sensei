# Project map

`.sensei/project.md` is what a new senior engineer would want on day one and cannot get cheaply from the tree: where the layers are, which file to copy for each kind of change, the team's words for things, and the rules nobody may break. `GATE context "<task>"` reads it before every task. It is not documentation: keep it under 60 lines.

## 1. Draft

`GATE map --write`. A script writes the draft from the tree alone (no model work): layers from folders with code, one typical file per kind (dto, endpoint, component, hook, service, repository, entity, migration, test), and dependencies from the manifests. It never overwrites an existing map.

## 2. Correct, once

Read only the draft and the files it names, not the repo.

- **Layers**: rename to what the team calls them; drop folders that are not code layers (scripts, samples).
- **Patterns**: each reference must be a typical, current example, the one you would tell a new colleague to copy. Open it; if it is odd (legacy, generated, unusually large), swap it for a better one of the same kind. One per kind. Add a kind the script missed if the repo has a strong pattern for it (validators, mappers, query handlers): `- <kind>: <path> — <what to copy>`.
- **Vocabulary**: ask the user in one question, with guesses from the UI labels or the README: "Words the team uses that differ from code names?" (for example `file, dosya: Reservation`). The router searches the code names when the task uses the word. Skip if none.
- **Dependencies**: keep the ones that shape how code is written (ORM, mediator, UI kit, query library). Drop the rest.
- **Constraints**: at most 5, only rules that break something when ignored and are not enforced by a build or test yet (`Domain never references Infrastructure`, `money is decimal, never double`). Take them from CLAUDE.md, architecture tests or the user. None is fine.

No commands here: they live in `.sensei/config.json`. No file lists: the router finds files.

## 3. Keep it true

- The map is not rebuilt per task. `GATE map --check` (also run by the session start and the retro) reports references that no longer exist and new code folders no layer covers.
- When it is stale, fix only those lines at the end of the current work (the retro proposes it). `GATE map --write --force` rebuilds the draft from scratch; use it only after a large restructuring, and keep the vocabulary and constraints.
- Commit it: the team shares one map.
