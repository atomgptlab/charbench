# CharacterizationBench (charbench)

## Ogham Memory

This project uses the **`charbench`** Ogham profile. At the start of every session in this directory, switch to it:

```
switch_profile(profile="charbench")
```

Read from and write to the `charbench` profile for all project context — decisions, findings, status, and preferences. Switch back to `default` only when leaving this project's scope.

**Session-start Ogham searches must run in the primary agent context**, not in a forked subagent. The primary agent needs this context to reason about the user's request — delegating it to a fork defeats the purpose. Do the profile switch and initial `hybrid_search` calls yourself, read the results yourself, and only then decide what to do.

## Lazy opening messages

If the user's first message is vague, underspecified, or could mean several different things — push back. Name the ambiguities, say what's missing, and ask for a sharper prompt. Do not start a research sweep on a guess. The user expects to be called out so they can clear context and start over with a real request.

## Manuscript (paper submodule)

Before interacting with the `paper/` directory (reading, editing, or any git operations), sync it with its remote first: `cd paper && git fetch && git pull && cd ..`. This ensures work starts from the latest version of the manuscript.
