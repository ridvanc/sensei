# Rule

Team rules live in `.sensei/team.md` and are read by every developer's `/sensei:do`, so Claude behaves the same for everyone in the repo.

1. Rewrite the request as one imperative line, specific to this repo and testable by a reviewer ("Run only the related test project with `--filter`", not "be careful with tests"). Personal taste (tone, language, verbosity) goes in the profile, not here.
2. If it contradicts a rule already loaded, show both and ask which one stays.
3. Append it as a `- ` line to `.sensei/team.md` (create the file with a `# Team rules` heading if missing). For a rule shared by several repos, write it in the shared repo's `team.md` and tell the user the other repos pick it up through `## Extends` in their own `team.md`.
4. Follow the rule from now on in this session too. Tell the user that `.sensei/team.md` must be committed for teammates to get it.
