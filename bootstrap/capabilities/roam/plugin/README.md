# Bunker

Adds the SSH machines Pi Roam works on, which Roam doesn't take from `pi.json`. [Pi Roam's capability](../README.md) says how to change them.

It keeps the model of every project directly under Pi on the global one from `pi.json`. Roam copies the global model into a project when it is made, and a project can't inherit it. A model picked in a project's Session defaults is replaced at the next global change or server start.

It starts compaction where Claude Code and Codex start theirs. The summary is written in the background while the run goes on; a run waits for it only at 400K on Claude, or 16K short of the window on ChatGPT models. Roam's catalog lists some ChatGPT models with a smaller window than Codex does, so when the server starts and daily after that, Bunker copies the windows from pod042's `~/.codex/models_cache.json`, the list Codex last fetched, into the provider's model overrides. A window changed by hand there is replaced.

It also renews Roam's own model sign-ins when the server starts and daily after that, since Roam renews one only when a request uses it. ChatGPT's is the exception: Roam refuses to renew a provider with model overrides outside a model request, and it counts one as overridden for good after the first override. OpenAI ends a sign-in left 30 days without a renewal, so after 30 days without a ChatGPT request in Roam, sign in again. A failure goes to the server's log.
