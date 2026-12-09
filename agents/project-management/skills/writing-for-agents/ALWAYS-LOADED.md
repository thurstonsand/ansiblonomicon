# Always-loaded guidance

The always-loaded branch of [`writing-for-agents`](SKILL.md): a repo's root `AGENTS.md` and everything it `@`-imports (`DEV.md`, `CONTEXT.md`), any `AGENTS.md` in a directory a session works in, and the owner's global `AGENTS.md`. Every line is context load on every turn of every session, so the pruning rules in `SKILL.md` apply here at their hardest. Left alone, these files grow by a command, a runbook, or a status line per feature commit.

## Who changes it

- The owner approves every addition. Propose the exact text, and write it once they approve.
- Correct text a change made wrong the same way: propose the fix and hold the commit for the answer.
- A skill that writes to these files proposes the same way.
- Change rarely. A quiet file beats a churning one, for the owner reviewing it and for the sessions loading it.

## What earns a place

- **Ethos**: how the owner chooses between two options that would both work. It stays even when no single task needs it.
- **Ground rules**: how the repo is built, stated as behavior.
- **Vocabulary**: one line per term, definitions only. Behavior folded into a definition belongs in a design doc, a README, or code.
- **The few commands and gotchas nearly every session hits**, such as how to verify, and what a command does to the machine the agent runs on.
- **Pointers**: one line naming where an area's detail lives and what to look for there, and nothing more. Skills need none, since their descriptions are already loaded.

## Trimming

1. **Measure** what a session loads: the root file, every `@`-import, and nested files in directories sessions work in. Run `git log` on each to see what has been growing it.
2. **Script it first** (see Pruning in `SKILL.md`). A procedure with prerequisites becomes one command that sets them up. Running the scripted version once audits the prose: it surfaces the unwritten manual steps and the lines already wrong.
3. **Triage each remaining chunk**, in order:
   - Does nearly every session need it? It stays.
   - Is it a procedure, or about one area? It moves to a skill, or to a README in that area's directory, behind a one-line pointer.
   - Is it rare reference? It goes to a doc under `docs/`.
   - Is it history, a duplicate, or a cache? Drop it. Dated status lines belong in commit messages.
4. **Move verbatim with a script**, so the diff shows where text went, and reword in a separate pass.
5. **Propose the bold cut.** Anything held back as possible taste goes to the owner as a question.
6. **Report** the before and after size, where each moved chunk went, what was dropped and why, and the questions left.

## Smells

- **"Register it in two places."** Check `git log` for why, then fix the code so the guidance names one place.
- **Copies for other tools.** Keep one real `AGENTS.md`; a `CLAUDE.md` is `@AGENTS.md` or absent. Mirrors synced by a git hook go stale wherever hooks don't run, orbs included. Copies for tools the owner no longer uses go, with their sync scripts.
- **Large or vendor files behind `@`.** Point at them instead. Regenerate vendor text verbatim from the installed version with a task, rather than trimming it.
- **A list the agent reads as a limit**, such as a secrets file read as everything in the vault. Say what the list is.

## Deliberate duplicates

- A README holds the full version for humans. Always-loaded guidance repeats one line of it only when that line changes what an agent does in a session that never opens the README.
- A repo whose CI runs an agent, such as a review action, doesn't load the owner's global `AGENTS.md`, so a repo rule repeating it may be deliberate.
