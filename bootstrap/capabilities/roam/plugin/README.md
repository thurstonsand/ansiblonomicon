# Bunker

Adds the SSH machines Pi Roam works on, which Roam doesn't take from `pi.json`. [Pi Roam's capability](../README.md) says how to change them.

It keeps the model of every project directly under Pi on the global one from `pi.json`. Roam copies the global model into a project when it is made, and a project can't inherit it. A model picked in a project's Session defaults is replaced at the next global change or server start.

It also renews Roam's own model sign-ins, such as ChatGPT, when the server starts and daily after that. Roam renews one only when a request uses it, and OpenAI ends one left 30 days without a renewal. A failure goes to the server's log.
