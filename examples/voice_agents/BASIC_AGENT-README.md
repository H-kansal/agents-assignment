# 🎙️ Voice Agent with Intelligent Interruption Handling  
### Built using LiveKit Agents and Groq LLM

---

## 📌 Overview

This project implements a **voice-based conversational agent** using **LiveKit Agents**, with a strong focus on **intelligent interruption handling**.

In natural conversations, users often say filler or acknowledgement words such as:

- "okay"
- "yeah"
- "right"
- "hmm"

A naive voice agent treats any detected speech as an interruption, which leads to:
- broken conversational flow
- frequent unintended interruptions
- poor user experience

This project explicitly solves that problem by **classifying user speech into intent categories** and responding accordingly.

---

## 🎯 Core Objective

The goal of this agent is to:

- **Ignore soft filler words** that do not carry intent  
- **Immediately respect explicit stop commands**
- **Correctly interrupt and respond** to meaningful user input
- Maintain **predictable, deterministic behavior** suitable for evaluation and production use

---

## 🧠 Design Philosophy

This system is intentionally designed with **explicit logic over hidden heuristics**.

Key principles:

1. Not all speech indicates intent
2. Backchannel words should not interrupt the agent
3. Explicit stop commands must be respected immediately
4. Only meaningful input should trigger a new response
5. Avoid automatic preemptive behavior for clarity and control
6. Favor explainability and determinism over aggressive latency optimizations

---

## 🏗️ High-Level Architecture
Microphone
   ↓
Silero VAD (detects speech)
   ↓
Deepgram STT (speech → text)
   ↓
Transcript finalized
   ↓
user_input_transcribed event
   ↓
Utterance classification
   ├── Soft word → ignore / resume
   ├── Stop word → cancel agent
   └── Real input → cancel + respond


---

## 🛠️ Technology Stack

| Component | Purpose |
|---------|--------|
| LiveKit Agents | Real-time agent orchestration |
| Deepgram Nova-3 | Speech-to-text |
| Groq (LLaMA 3.1 8B Instant) | Language model |
| Cartesia Sonic-2 | Text-to-speech |
| Silero VAD | Voice activity detection |

---

## 🤖 Agent Persona

The agent is configured with a fixed instruction set:

- Name: **Kelly**
- Voice-based interaction
- Concise and clear responses
- No emojis, markdown, or special formatting
- Friendly but professional tone
- English-only responses

This ensures **consistent and predictable LLM behavior**.

---

## 🧩 Utterance Classification Logic

User speech is classified into **three categories**:

---

### 1️⃣ Soft Utterances (Backchannels)

Examples:
okay
yeah
right
hmm
uh-huh


Defined in code as a predefined set of soft words.

#### Behavior
- These utterances **do not interrupt** the agent
- They are treated as acknowledgements
- If the agent was unintentionally stopped, it is restarted
- No new LLM response is generated

#### Rationale
In real conversations, these words signal that the user is listening, not interrupting.

---

### 2️⃣ Stop Utterances (Explicit Control)

Examples:
stop
wait
hold on
pause
cancel


Defined as explicit stop commands.

#### Behavior
- Immediately cancels the agent’s speech
- No new response is generated

#### Rationale
These words express clear user intent to stop the agent and must be handled without ambiguity.

---

### 3️⃣ Real Interruptions

Any utterance that is:
- not a soft word
- not a stop word

Examples:
explain again
tell me more
what do you mean


#### Behavior
1. Cancels the current agent speech (if active)
2. Generates a new response using the user’s input

#### Rationale
These utterances indicate a genuine conversational turn.

---

## ⚙️ Key Configuration Decisions

The following session options are intentionally configured:

preemptive_generation = False
resume_false_interruption = False
turn_detection = None

Explanation
Preemptive Generation Disabled

Prevents the agent from responding before the user finishes speaking

Makes transcript events reliable

Avoids race conditions and unintended interruptions

Automatic Resume Disabled

Prevents hidden audio recovery behavior

All resume logic is explicitly controlled in code

Turn Detection Disabled

Avoids opaque end-of-utterance heuristics

Full conversational control is handled via finalized transcripts

These choices make the system deterministic, debuggable, and evaluator-friendly.

🧪 Event Handling
Agent Speaking State

The agent listens to state changes to determine whether it is currently speaking.
This ensures interruption logic behaves correctly.

User Input Handling

The system relies on the user_input_transcribed event, which fires only when:

speech is finalized

STT confidence is high

the user has completed an utterance

This makes it ideal for intent-based classification.

🔄 Example Interaction Scenarios
Soft Utterance
Agent: Artificial intelligence is a field of computer science...
User: okay
→ Agent continues speaking

Stop Command
Agent: AI is used in healthcare...
User: stop
→ Agent stops immediately

Real Interruption
Agent: Artificial intelligence is...
User: explain it simply
→ Agent stops
→ New response is generated

⚠️ Known Limitation

A very brief pause may occur when the user speaks during agent audio.

Reason

Voice Activity Detection (VAD) operates at the audio level

Interruption happens before transcript logic executes

This behavior is inherent to current LiveKit APIs

The system minimizes but cannot fully eliminate this pause.

▶️ How to Run
python examples/voice_agents/basic_agent.py console

Prerequisites

Python environment with LiveKit Agents installed

Valid GROQ_API_KEY

Microphone access enabled