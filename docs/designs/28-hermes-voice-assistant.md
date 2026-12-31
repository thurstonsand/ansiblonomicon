# Hermes-backed household voice assistant

Status: Proposed

## Motivation

Home Assistant's built-in Assist pipeline is stateless across short pauses. In Home Assistant Core (`2026.12.4`), `ChatSession` expires after a hardcoded five minutes in memory (`CONVERSATION_TIMEOUT = timedelta(minutes=5)`), every satellite wake-word run and `assist_satellite.start_conversation` call mints a fresh `conversation_id`, and follow-up listening relies on a fragile heuristic (whether the assistant's last character is `?`). There is no speaker routing, no cross-surface continuity between voice and chat, and no way for a slow background task to return its result into an ongoing conversation for the model to interpret.

This design defines the requirements for moving the household assistant brain onto **Hermes Agent** (`NousResearch/hermes-agent`) running on `pod042`, keeping Home Assistant and FutureProofHomes Satellite1 hardware as the smart-home execution plane and audio transport.

## Current baseline

The following is already live and serves as the starting point:

- **Hardware:** One FutureProofHomes Satellite1 (`v0.3.0`, XMOS `v1.2.0`, `Black Crossover (after 9/26)` EQ) on the Scanners VLAN, registered in `terraform/unifi/clients.tf` (`thurston_office_satellite1`) and assigned to `Thurston Office` in Home Assistant (`assist_satellite.thurston_office_satellite1`, `supported_features: 3` = `ANNOUNCE | START_CONVERSATION`, plus onboard mmWave `binary_sensor.thurston_office_satellite1_room_presence`).
- **Curated HA control surface:** ~56 Assist-exposed entities covering four scene-backed rooms (each with an on/off template `light.*_lights` and a stateful `select.*_lighting` helper), standard dimmable lights, Matter Nest thermostats, locks, garage cover/parking sensors, espresso machine, OpenSprinkler, Matic vacuums, Prusa 3D printer status, media players, and weather.
- **Voice output:** ElevenLabs `2B (Eng)` cloned voice (`dxbn2JXzPNmXAT9Xwz0N`) on `eleven_v4_turbo`.
- **Current Track A Assist pipeline:** Claude Sonnet 5.5 (adaptive thinking, low effort, uncapped `max_tokens`) with Claude Haiku 5.5 and a factual `Claude Sonnet 5.5 (Heavy)` (`ha-mcp` toolsearch) backend available alongside it.

## Requirements

### 1. Per-person profiles with isolated memory, persona, and tools

The assistant must serve multiple household members without blending their context, personalities, or private tools.

- **Separate profiles by person/role:** Start with `thurston`, `marianne`, and `guest`.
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
- **Presence-aware delivery:** If the originating room is occupied (via Satellite1's mmWave presence sensor), deliver the model's reply to the satellite—using `assist_satellite.start_conversation` when the model expects a reply (opening the mic straight back into the same persistent thread) or `assist_satellite.announce` when informational. If the room is empty, route to a mobile notification instead of speaking to an empty room.

### 6. Remote Web and mobile access via Cloudflare Tunnel

- Expose Hermes's Web UI and self-hosted mobile app gateway (iOS/Android) through `ansiblonomicon`'s existing Cloudflare Tunnel (`home` tunnel on `pod042`), not Tailscale.
- Authentication must work cleanly for both browser access and native mobile app clients without breaking mobile OAuth or push sync.

### 7. Host placement and performance discipline

- **Default host: `pod042`** (Intel Core i5-12600K 10C/16T, 94 GB RAM). Keeping Hermes, the voice bridge, and Home Assistant on the same Linux host avoids macOS permission friction and cross-host failure chains.
- **`pod153` offload only if proven necessary:** Do not split services onto `pod153` up front. Only consider offloading local STT/audio compute to Apple Silicon if measured latency on `pod042` cannot meet real-world voice targets.

### 8. Custom wake words

- Train custom `microWakeWord` models on Colab GPU (via Executor's `google-colab` app), augmenting synthetic samples with real near-field and far-field audio captured directly from the Satellite1 microphone array—supporting distinct per-person wake words (`thurston`, `marianne`, and `guest`) if wake-word-based routing is adopted.

## Ownership boundaries

- **`ansiblonomicon` (this repo):** Host deployment and orchestration on `pod042` (Docker Compose / mise), secrets via `fnox` (design 27), Cloudflare Tunnel / DNS / Access configuration, UniFi client records, and Home Assistant wiring.
- **Dedicated voice-bridge repository (if custom application code is needed):** Any custom HA conversation component, audio/STT/wake-word/speaker-ID proxy, or async callback bridge lives in its own repository rather than inside `ansiblonomicon`, with `ansiblonomicon` deploying its container/package.

## Directional pointers

These are verified capabilities from current tooling to orient implementation discovery—not prescribed designs:

- **Hermes Agent (`NousResearch/hermes-agent`):**
  - Enabling `API_SERVER_ENABLED=true` exposes an OpenAI-compatible HTTP server (default port `8642`: `/v1/chat/completions`, `/v1/responses`, `/v1/runs`) backed by the full tool-equipped agent and SQLite/FTS5 cross-session memory.
  - Supports per-request `model`, `provider`, and `model_options` overrides alongside persistent `session_id` / `X-Hermes-Session-Id`. Resolution precedence is `(1) session-pinned model` → `(2) per-request body override` → `(3) profile default`, so leaving sessions unpinned enables automatic Web-vs-Voice two-speed routing on the same thread.
  - Supports isolated profiles under `~/.hermes/profiles/<name>/` (multiplexed via `/p/<profile>/...`) with separate memory, skills, and credentials.
  - Speaks MCP natively (can connect directly to `ha-mcp` and scoped Executor MCP endpoints such as `https://mcp.executor.sh/mcp?connection=<id>`, where Amp exposes `tools.amp.puck` with `send` / `read_reply` and `tools.amp.orbs`). Also has an official HA plugin in `NousResearch/hermes-official-plugins`.
  - Self-hosted mobile app (iOS/Android) connects over HTTPS to the Hermes gateway (default port `9120`) using Nous Portal OAuth; Cloudflare Tunnel is a supported exposure path.
- **Wake-word routing & speaker identification:**
  - Satellite1 (`v0.3.0`) already exposes **two** concurrent on-device wake-word-to-assistant pipeline bindings natively (`select.*_wake_word` → `select.*_assistant` and `select.*_wake_word_2` → `select.*_assistant_2`), covering `thurston` and `marianne` with distinct pipelines and TTS voices out of the box. Adding a third wake word (`guest`) requires checking ESP32-S3 memory headroom for a third on-device `micro_wake_word` slot versus server-side `openWakeWord` or a fallback path.
  - If voiceprint routing is used instead (or alongside wake words), `witold-gren/home-assistant-assist-speaker-id` demonstrates a local CPU Wyoming STT proxy using `sherpa-onnx` with ECAPA-TDNN / CAM++ embeddings (~15–40 ms per utterance on `pod042`'s CPU).
- **Streaming STT & speech-to-speech options:**
  - Streaming STT: ElevenLabs Scribe Live (~150 ms streaming latency, ~$0.22/audio hr, same vendor as existing 2B TTS), Deepgram Nova-3 (~200–300 ms, ~$0.29/audio hr), or local `sherpa-onnx` `OnlineRecognizer` (~200–500 ms CPU, $0).
  - Speech-to-speech evaluation: OpenAI `gpt-live-1.2` (live on existing API key; Pipecat `OpenAILiveLLMService` + Client Delegation), Google `gemini-live-duplex-1` (live on existing API key; Pipecat + Live Interactions async tools), and Thinking Machines `Inkling Interaction` (waitlist API; fork-based parallel decoding + native MCP). `kyvaith/pipecat-homeassistant` is a directional starting point for bridging HA satellites to Pipecat.
- **Home Assistant Core hooks (`2026.12.4`):**
  - Custom conversation agents control `ConversationResult.continue_conversation` directly as a boolean (`assist_pipeline/default_pipeline.py:1030`), removing any dependency on trailing-`?` detection.
  - When a follow-up listen hears no speech, HA raises `stt-no-text-recognized` (`assist_pipeline/run.py:293`) without invoking the LLM or TTS.
  - `assist_satellite.start_conversation` (supported by Satellite1) plays `start_message` and opens the mic immediately; `assist_satellite.announce` speaks without opening the mic.
  - `assist_pipeline/device/capture` can record real room audio directly from the Satellite1 mic array for wake-word training.
- **Cloudflare Tunnel pattern:**
  - `terraform/cloudflare/locals.tf` (`tunnel_apps`) is the single source of truth for DNS and ingress on the `home` tunnel. Note that interactive Cloudflare Zero Trust Access login pages can break native mobile apps; mobile-facing gateway routes will need an Access posture compatible with Nous Portal OAuth.

## Suggested milestones

1. **Hermes foundation on `pod042`:** Deploy Hermes with `thurston`, `marianne`, and `guest` profiles; wire `fnox` secrets, Cloudflare Tunnel access for Web UI and mobile app, `ha-mcp`, and scoped Executor/Amp MCP; complete onboarding for Thurston and Marianne.
2. **Voice bridge and conversation loop:** Connect Home Assistant Assist to Hermes with room-area metadata, per-request fast voice model override, always-continue listening with `end_conversation` (spoken + silent dismiss), and model-in-the-loop async callbacks for Puck/long tasks gated by room presence.
3. **Profile routing, wake words, and audio stack:** Settle wake-word-based routing (custom per-person `microWakeWord` models trained with real Satellite1 captures, evaluating 2-slot vs. 3-slot `guest` support) versus local `sherpa-onnx` speaker ID; add streaming STT (ElevenLabs Scribe Live or alternative) with per-profile TTS; tune follow-up silence timeout and benchmark `pod042` latency.
4. **Speech-to-speech evaluation and evals:** Experiment with routing voice audio through full-duplex speech-to-speech models (`gpt-live-1.2`, `gemini-live-duplex-1`, or `Inkling Interaction`) backed by Hermes to compare responsiveness against the custom-voice STT/TTS stack, and run repeatable routing/delegation evals across profiles.

## Open questions for implementation

- **Wake-word routing vs. speaker ID (and third guest wake word):** Can Satellite1 run three concurrent `micro_wake_word` models (`thurston`, `marianne`, `guest`) cleanly within ESP32-S3 memory, or should `guest` use server-side wake-word detection / fallback routing, or does speaker ID remain useful alongside wake words?
- **STT/TTS vs. speech-to-speech boundary:** How cleanly can the voice bridge keep its audio front end modular so we can test `gpt-live-1.2` / `gemini-live-duplex-1` against the custom-voice STT/TTS path without duplicating Hermes session, memory, or tool wiring?
- **Cloudflare Access vs. mobile app auth:** Which exact Hermes gateway routes serve the browser Web UI versus the iOS/Android app, and how should Cloudflare Access and Nous Portal OAuth be layered so neither breaks?
- **Bridge packaging:** How much of Milestone 2 can live cleanly inside Hermes plugins / existing HA integrations versus a small dedicated voice-bridge repository (custom HA conversation component + audio/STT/wake-word proxy)?
- **Per-speaker TTS switching:** If using wake-word routing, HA's separate pipelines handle per-profile TTS natively; if using a single wake word with speaker ID, whether HA Assist can switch TTS voice dynamically or needs TTS routing inside the voice bridge.
- **Silence timeout ergonomics:** What the stock Satellite1 / ESPHome follow-up VAD timeout is in practice, and whether reaching a comfortable ~10–15 second follow-up window requires an ESPHome config tweak or handling in the audio proxy.
