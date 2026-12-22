# Bunker

Adds the SSH machines Pi Roam works on, which Roam doesn't take from `pi.json`. [Pi Roam's capability](../README.md) says how to change them.

It also renews Roam's own model sign-ins, such as ChatGPT, when the server starts and daily after that. Roam renews one only when a request uses it, and OpenAI ends one left 30 days without a renewal. A failure goes to the server's log.
