# Hermes-backed household voice assistant

Status: Accepted

## Motivation

Home Assistant's built-in Assist pipeline is stateless across short pauses. In Home Assistant Core (`2026.12.4`), `ChatSession` expires after a hardcoded five minutes in memory (`CONVERSATION_TIMEOUT = timedelta(minutes=5)`), every satellite wake-word run and `assist_satellite.start_conversation` call mints a fresh `conversation_id`, and follow-up listening relies on a fragile heuristic (whether the assistant's last character is `?`). There is no speaker routing, no cross-surface continuity between voice and chat, and no way for a slow background task to return its result into an ongoing conversation for the model to interpret.

This design defines the requirements for moving the household assistant brain onto **Hermes Agent** (`NousResearch/hermes-agent`) running on `pod042`, with FutureProofHomes Satellite1 hardware as the voice endpoint. Home Assistant stays as the tool that reads and controls devices, but carries no audio and holds no conversation.

## Current baseline

The following is already live and serves as the starting point:

- **Hardware:** One FutureProofHomes Satellite1 (`v0.3.0`, XMOS `v1.2.0`, `Black Crossover (after 9/26)` EQ) on the Scanners VLAN, registered in `terraform/unifi/clients.tf` (`thurston_office_satellite1`) and assigned to `Thurston Office` in Home Assistant (`assist_satellite.thurston_office_satellite1`, `supported_features: 3` = `ANNOUNCE | START_CONVERSATION`, plus onboard mmWave `binary_sensor.thurston_office_satellite1_room_presence`).
- **Curated HA control surface:** ~56 Assist-exposed entities covering four scene-backed rooms (each with an on/off template `light.*_lights` and a stateful `select.*_lighting` helper), standard dimmable lights, Matter Nest thermostats, locks, garage cover/parking sensors, espresso machine, OpenSprinkler, Matic vacuums, Prusa 3D printer status, media players, and weather.
- **Voice output:** ElevenLabs `2B (Eng)` cloned voice (`dxbn2JXzPNmXAT9Xwz0N`) on `eleven_v4_turbo`.
- **Current Track A Assist pipeline:** Claude Sonnet 5.5 (adaptive thinking, low effort, uncapped `max_tokens`) with Claude Haiku 5.5 and a factual `Claude Sonnet 5.5 (Heavy)` (`ha-mcp` toolsearch) backend available alongside it.

## Requirements

### 1. Per-person profiles with isolated memory, persona, and tools

The assistant must serve multiple household members without blending their context, personalities, or private tools.

- **Separate profiles by person/role:** Start with `thurston`, `marianne`, and `guest`. They are profiles of one Hermes gateway, so anyone signed in can switch between them. Profiles keep conversations, memory and personality apart for the people using them; they are not a security boundary.
- **Independent onboarding and identity:** Each person configures their own personality, preferences, and voice output. Thurston retains the Unit 2B persona and cloned voice; Marianne completes her own onboarding and selects whatever personality and voice she wants; `guest` uses a minimal, neutral house assistant.
- **Independent memory and long-lived continuity:** Each profile maintains a single continuous conversation thread across voice, web, and mobile rather than resetting every few minutes. Context stays bounded over time through rolling background compaction and durable per-profile memory.
- **Per-profile tool scoping:** Household controls (Home Assistant) are shared across profiles, while personal tools stay isolated—for example, Executor/Amp coding workflows on `thurston`, personal integrations such as Gmail or calendar on `marianne`, and basic room-safe controls only on `guest`.

### 2. Two-speed model routing across surfaces

The same profile and persistent thread must automatically match model speed to the interaction surface without splitting context:

- **Web UI and mobile app:** Default to the profile's full-capability frontier model (e.g., Claude Opus or GPT Astra) where longer think time and walk-away tasks are expected.
- **Voice satellites:** Automatically override each voice turn to a fast model (e.g., Claude Sonnet at low effort or Haiku) with spoken-output framing (brief responses, natural human device names, no raw entity IDs, underscores, or markdown).

### 3. Profile routing, wake words, and audio transport

- **Per-person profile routing:** Incoming voice turns must land in the right profile (`thurston`, `marianne`, or `guest`) without blending personal context or tools. Two routing mechanisms are on the table (and may be combined):
  - **Wake-word-based routing (preferred if cleanly feasible):** Each household member uses their own custom wake word (Thurston's wake word → `thurston`, Marianne's wake word → `marianne`, plus a third shared wake word for visitors → `guest`). This avoids voiceprint enrollment and misclassification entirely and maps directly to per-profile pipelines and TTS voices.
  - **Local speaker identification (alternative or fallback):** Classify raw incoming audio locally against enrolled voiceprints (`thurston`, `marianne`, unrecognized → `guest`), which also suppresses TV/background dialogue from polluting personal threads.
- **Room context:** Every voice turn carries the originating satellite's area so terse commands (_"turn on the lights"_) target the current room cleanly—including scene-backed rooms and non-intent tools.
- **Audio transport & speech-to-speech evaluation:** Keep the voice/audio front end cleanly decoupled from Hermes so we can evaluate two audio-layer architectures against the same persistent profiles and tools:
  - **STT → Hermes → TTS (initial default):** Prioritized first because Thurston prefers keeping his custom cloned 2B voice (and letting Marianne choose her own TTS voice). STT should be fast, streaming, and swappable (preferring ElevenLabs Scribe Live or Deepgram Nova-3 for cloud speed, with local `sherpa-onnx` as an offline fallback).
  - **Full-duplex speech-to-speech (open evaluation):** Route satellite audio directly into a native speech-to-speech model (e.g., OpenAI `gpt-live-1.2`, Google `gemini-live-duplex-1`, or Thinking Machines `Inkling Interaction`) backed by Hermes for persistent memory, tools, and async work. Deferred behind the custom-voice pipeline initially, but explicitly in scope to test and compare before settling the final audio architecture.

### 4. Always-continue conversation with agent-controlled exit

Rather than requiring a wake word for every follow-up or relying on trailing question marks:

- **Open by default:** Every voice turn assumes an ongoing back-and-forth (`continue_conversation = true`) unless the agent explicitly ends it.
- **Explicit exit tool (`end_conversation`):**
  - _Spoken close:_ When the user wraps up (_"thanks, I'm good"_), the agent may deliver a brief closing line and stop listening.
  - _Silent dismiss:_ When woken accidentally or hearing ambient room chatter not addressed to it, the agent ends listening immediately with no TTS output at all.
- **Graceful walk-away:** If the user stops talking or leaves the room while the mic is open, a generous silence timeout (target ~10–15 seconds, to be validated against satellite ergonomics) returns the satellite quietly to idle without invoking the LLM or playing an error prompt.

### 5. Model-in-the-loop async callbacks

Long-running work—such as coding or repository tasks delegated to Amp (via Executor's Puck interface) or extended Home Assistant investigations—must never block a voice turn or dump raw tool output directly to TTS.

- **Non-blocking handoff:** Tasks that do not finish within a few seconds return immediately so the voice turn completes naturally.
- **Model interprets the completion:** When the background task finishes (or pauses needing user input/approval), its result is injected into the originating profile's persistent thread **as an input event to the model**. The model decides how to respond in context—accounting for whether the conversation has moved on—and produces the spoken message.
- **Presence-aware delivery:** If the originating room is occupied (via Satellite1's mmWave presence sensor), deliver the model's reply to the satellite, starting a conversation when the model expects a reply (opening the mic straight back into the same persistent thread) or a plain announcement when informational. If the room is empty, route to a mobile notification instead of speaking to an empty room.

### 6. Remote Web and mobile access via Cloudflare Tunnel

- Expose Hermes's Web UI and self-hosted mobile app gateway (iOS/Android) through `ansiblonomicon`'s existing Cloudflare Tunnel (`home` tunnel on `pod042`), not Tailscale.
- Authentication must work cleanly for both browser access and native mobile app clients without breaking mobile OAuth or push sync.

### 7. Host placement and performance discipline

- **Default host: `pod042`** (Intel Core i5-12600K 10C/16T, 94 GB RAM). Keeping Hermes and the voice bridge on the same Linux host as Home Assistant avoids macOS permission friction and cross-host failure chains.
- **`pod153` offload only if proven necessary:** Do not split services onto `pod153` up front. Only consider offloading local STT/audio compute to Apple Silicon if measured latency on `pod042` cannot meet real-world voice targets.

### 8. Custom wake words

- Train custom `microWakeWord` models on Colab GPU (via Executor's `google-colab` app), augmenting synthetic samples with real near-field and far-field audio captured directly from the Satellite1 microphone array—supporting distinct per-person wake words (`thurston`, `marianne`, and `guest`) if wake-word-based routing is adopted.

## Ownership boundaries

- **`ansiblonomicon` (this repo):** Host deployment and orchestration on `pod042` (Docker Compose / mise), secrets via `fnox` (design 27), Cloudflare Tunnel / DNS / Access configuration, UniFi client records and firewall rules, and Hermes's access to Home Assistant.
- **Dedicated voice-bridge repository:** The service that connects speakers to Hermes, including any wake-word, speaker-ID or callback code, lives in its own repository rather than inside `ansiblonomicon`, with `ansiblonomicon` deploying its container/package.

## Directional pointers

These are verified capabilities from current tooling to orient implementation discovery—not prescribed designs:

- **Hermes Agent (`NousResearch/hermes-agent`):**
  - The voice bridge uses the gateway WebSocket, not the API server; see [Shared thread and voice model](#shared-thread-and-voice-model).
  - Enabling `API_SERVER_ENABLED=true` exposes an OpenAI-compatible HTTP server (default port `8642`: `/v1/chat/completions`, `/v1/responses`, `/v1/runs`) backed by the full tool-equipped agent and SQLite/FTS5 cross-session memory.
  - Supports per-request `model`, `provider`, and `model_options` overrides alongside persistent `session_id` / `X-Hermes-Session-Id`. Resolution precedence is `(1) session-pinned model` → `(2) per-request body override` → `(3) profile default`. These overrides do not reach a thread the Web UI owns.
  - Speaks MCP natively (can connect directly to `ha-mcp` and scoped Executor MCP endpoints such as `https://mcp.executor.sh/mcp?connection=<id>`, where Amp exposes `tools.amp.puck` with `send` / `read_reply` and `tools.amp.orbs`). Also has an official HA plugin in `NousResearch/hermes-official-plugins`.
  - Self-hosted mobile app (iOS/Android) connects over HTTPS to the Hermes gateway (default port `9120`) using Nous Portal OAuth or any OpenID Connect provider; Cloudflare Tunnel is a supported exposure path.
- **Wake-word routing & speaker identification:**
  - Satellite1 (`v0.3.0`) already exposes **two** concurrent on-device wake-word-to-assistant pipeline bindings natively (`select.*_wake_word` → `select.*_assistant` and `select.*_wake_word_2` → `select.*_assistant_2`), covering `thurston` and `marianne` with distinct pipelines and TTS voices out of the box. Adding a third wake word (`guest`) requires checking ESP32-S3 memory headroom for a third on-device `micro_wake_word` slot versus server-side `openWakeWord` or a fallback path.
  - If voiceprint routing is used instead (or alongside wake words), `witold-gren/home-assistant-assist-speaker-id` demonstrates a local CPU Wyoming STT proxy using `sherpa-onnx` with ECAPA-TDNN / CAM++ embeddings (~15–40 ms per utterance on `pod042`'s CPU).
- **Streaming STT & speech-to-speech options:**
  - Streaming STT: ElevenLabs Scribe Live (~150 ms streaming latency, ~$0.22/audio hr, same vendor as existing 2B TTS), Deepgram Nova-3 (~200–300 ms, ~$0.29/audio hr), or local `sherpa-onnx` `OnlineRecognizer` (~200–500 ms CPU, $0).
  - Speech-to-speech evaluation: OpenAI `gpt-live-1.2` (live on existing API key; Pipecat `OpenAILiveLLMService` + Client Delegation), Google `gemini-live-duplex-1` (live on existing API key; Pipecat + Live Interactions async tools), and Thinking Machines `Inkling Interaction` (waitlist API; fork-based parallel decoding + native MCP). `kyvaith/pipecat-homeassistant` is a directional starting point for bridging HA satellites to Pipecat.
- **Cloudflare Tunnel pattern:**
  - `terraform/cloudflare/locals.tf` (`tunnel_apps`) is the single source of truth for DNS and ingress on the `home` tunnel.

## Suggested milestones

1. **Hermes foundation on `pod042`:** Deploy Hermes with `thurston`, `marianne`, and `guest` profiles; wire `fnox` secrets, Cloudflare Tunnel access for Web UI and mobile app, `ha-mcp`, and scoped Executor/Amp MCP; complete onboarding for Thurston and Marianne.
2. **Voice bridge and conversation loop:** Connect Satellite1 to Hermes directly, first proving one spoken turn and playback over its Wi-Fi, then adding room metadata, the voice model, always-continue listening with `end_conversation` (spoken + silent dismiss), and model-in-the-loop async callbacks for Puck/long tasks gated by room presence.
3. **Profile routing, wake words, and audio stack:** Settle wake-word-based routing (custom per-person `microWakeWord` models trained with real Satellite1 captures, evaluating 2-slot vs. 3-slot `guest` support) versus local `sherpa-onnx` speaker ID; add streaming STT (ElevenLabs Scribe Live or alternative) with per-profile TTS; tune turn endings for long monologues and benchmark `pod042` latency.
4. **Speech-to-speech evaluation and evals:** Experiment with routing voice audio through full-duplex speech-to-speech models (`gpt-live-1.2`, `gemini-live-duplex-1`, or `Inkling Interaction`) backed by Hermes to compare responsiveness against the custom-voice STT/TTS stack, and run repeatable routing/delegation evals across profiles.

## Settled in discovery

Checked against Hermes `v1.1.2`, Home Assistant Core `2026.12.4`, and the Satellite1 firmware source.

### Profiles

One container runs one gateway that serves all three profiles. `thurston` is the gateway's built-in `default` profile under a display name, which avoids a fourth, unused agent in the switcher.

### Claude subscription

Turns run through Nous's [`claude-subscription-directsdk`](https://github.com/NousResearch/hermes-official-plugins/tree/main/claude-subscription-directsdk) plugin, which drives the Claude Code CLI and draws on Thurston's Claude plan. No Anthropic API key reaches Hermes. Hermes's own Anthropic sign-in is not used, because it bills every request as paid extra usage. The plan has extra usage disabled, so reaching a limit stops turns instead of charging for them. Doppelclaude is the fallback if the plugin stops working.

### Other models

Cerebras is a custom provider under `managed/config.yaml`, for trying very fast models. Its key bills per token. OpenAI uses Hermes's `openai-codex` provider, which signs in to a ChatGPT plan with a device code; that sign-in also covers GPT-Live.

### Web and mobile routes

One listener on port 9120 serves everything: the Web UI, its `/api/*` routes and `/api/ws` socket, and the mobile and desktop apps, which sign in through `/auth/native/*` and then use the same API. No path split puts an Access login page in front of the browser alone, and upstream says that page breaks the apps.

Cloudflare Access is the identity provider instead. Hermes supports any OpenID Connect provider, so `hermes.thurstons.house` sends people to Access, which signs them in with Google and admits only the listed accounts. Nous Portal sign-in would admit a single Nous account for the whole household. Access therefore guards the sign-in, and Hermes guards every other request: `/api/*` answers 401 without a session or the deployment token. Everyone admitted is an owner who can open any profile. Sign-in from the mobile app through Access is still untested.

### Shared thread and voice model

Each profile has one permanent conversation, the Bot Chat, which the Web UI and mobile app open by default. The bridge attaches to it over `/api/ws` and sends `prompt.submit` with `voice_turn: true`, which runs that turn on `auxiliary.voice_chat` (Claude Sonnet) while typed turns stay on Claude Opus. A test on one conversation confirmed that a voice turn ran on Sonnet and recalled what a typed turn had said.

The API server cannot do this. It refuses sessions another surface owns with HTTP 409, and a turn it delivers to the Bot Chat drops the request's model.

### What runs on the speaker

Satellite1 keeps FutureProofHomes' ESPHome firmware. It detects the wake word itself, then streams microphone audio to whichever client has subscribed to its voice assistant over the ESPHome API. Home Assistant is only one such client, and nothing in the protocol requires it. A read-only connection from pod042 confirmed that the device accepts a second client and supports audio over the API, timers, announcements and starting a conversation.

The bridge becomes that client. The device serves one voice client at a time and the newest wins, so Home Assistant's `assist_satellite` entity must be disabled. Its other Satellite1 entities, such as temperature and presence, keep working.

The device does not accept pushed audio. It plays replies by fetching a URL, so the bridge also serves audio over HTTP. UniFi currently blocks both directions between pod042 and the Scanners network: the bridge needs to reach the speaker on port 6053, and the speaker needs to reach the bridge's audio port.

### Wake words

Use wake words for Thurston and Marianne. The speaker names the wake word it heard when it starts a turn, and the bridge maps that name to a profile and its voice. Home Assistant's limit of two wake words no longer applies.

The firmware enables every model it is told to and already loads a third, `stop`. Whether three custom models fit in memory with acceptable false-wake rates still needs measuring on the device. Until then `guest` has no wake word. The stock firmware includes `Okay Nabu` and `Hey Jarvis`, which are enough to test routing without flashing. Custom words need our own firmware build, because ESPHome ignores the custom models Home Assistant offers it. The build is FutureProofHomes' configuration plus our models, installed over Wi-Fi.

Speaker ID stays a fallback, because it adds enrollment and misclassification to a problem two wake words already solve.

### Voice bridge

The bridge is one service on pod042, in its own repository. Hermes already does most of the voice work for its desktop app, over the same listener the Web UI uses:

- `/api/audio/transcribe-stream` transcribes audio as it arrives, through ElevenLabs, OpenAI or xAI.
- `/api/ws` runs the turn on the profile's conversation, with the voice model.
- `/api/audio/speak-stream` speaks the reply sentence by sentence in the profile's configured voice.
- `/api/audio/voice-live/session` opens a GPT-Live speech-to-speech call. It can use the ChatGPT plan, within that plan's weekly voice allowance.

The bridge signs in with Hermes's deployment session token, which works beside a sign-in provider, and holds no speech or model credentials.

It has to add:

- the ESPHome connection, wake-word routing and the room each speaker is in
- detection of the end of a turn, follow-up listening and `end_conversation`
- the HTTP audio the speaker fetches, in the FLAC format it asks for
- interruption, spoken timers, and callbacks that check whether the room is occupied

[`praharshbhatt/hermes-jarvis`](https://github.com/praharshbhatt/hermes-jarvis) and [`ottocoster/voicepe-standalone`](https://github.com/ottocoster/voicepe-standalone) prove the ESPHome half on Home Assistant's Voice PE and are references, not dependencies. The first uses Hermes's API server, which cannot join the shared conversation, is GPL-3, and speaks only through Piper. The second is a single script with no license.

### End of a turn

The bridge decides when someone has finished, so none of Home Assistant's limits apply, including its fixed 15 seconds per listen. Hermes's desktop app sets the pattern: it waits 0.6 seconds after a sentence that reads as finished and up to 1.4 seconds after one that trails off. Both are settings.

The speaker's wake sound plays before its microphone opens and hides a question asked in one breath, so it is switched off.

A turn has no length limit. ElevenLabs drops words from a long stretch of speech without a pause, so the bridge starts a new transcription at a breath and joins the pieces. Pausing to think still trades against quick replies. Speech-to-speech avoids that trade, and `voicepe-standalone` shows the same firmware family can keep listening while it speaks, by playing the reply as media instead of ending the voice session.

## Open questions

- Whether three custom wake-word models run well on Satellite1, and how `guest` is reached if they do not.
- Why Satellite1 lost most large packets for several hours on 2026-12-31, so that replies stalled, and then recovered at the same signal strength. The cause is unknown. FutureProofHomes sells a board that gives it wired Ethernet.
- Whether Satellite1 cancels its own voice well enough to be interrupted while it speaks.
- Whether `end_conversation` can close silently without the satellite playing a sound.
