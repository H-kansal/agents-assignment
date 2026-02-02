import logging
from dotenv import load_dotenv
from enum import Enum

from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RunContext,
    cli,
    metrics,
    room_io,
    UserInputTranscribedEvent,
)

from livekit.plugins import groq
from livekit.plugins import silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("basic-agent")
load_dotenv()

# -----------------------------
# INTERRUPTION WORD SETS
# -----------------------------

SOFT_WORDS = {
    "yeah", "yes", "ok", "okay", "right", "great",
    "hmm", "uh-huh", "uh huh", "mm-hmm"
}

STOP_WORDS = {
    "stop", "wait", "hold", "hold on", "pause", "cancel"
}

def normalize(text: str) -> str:
    return text.lower().strip() if text else ""

def is_soft_utterance(text: str) -> bool:
    t = normalize(text)
    if t.endswith('.'):
        t = t[:-1].strip()
    return t in SOFT_WORDS

def is_stop_utterance(text: str) -> bool:
    t = normalize(text)
    if t.endswith('.'):
        t = t[:-1].strip()
    return t in STOP_WORDS


# -----------------------------
# AGENT
# -----------------------------

class MyAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "Your name is Kelly. You interact with users via voice. "
                "Keep responses concise and to the point. "
                "Do not use emojis, markdown, or special characters. "
                "You are curious, friendly, and slightly humorous. "
                "You speak English."
            )
        )

    async def on_enter(self):
        self.session.generate_reply()


# -----------------------------
# SERVER SETUP
# -----------------------------

server = AgentServer()

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()

server.setup_fnc = prewarm


# -----------------------------
# ENTRYPOINT
# -----------------------------

@server.rtc_session()
async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room": ctx.room.name}

    session = AgentSession(
        stt="deepgram/nova-3",

        llm=groq.LLM(
            model="llama-3.1-8b-instant",
        ),

        tts="cartesia/sonic-2:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",

        turn_detection=None,
        vad=ctx.proc.userdata["vad"],

        # 🔑 THESE ARE IMPORTANT
        preemptive_generation=False,
        resume_false_interruption=False,
        # false_interruption_timeout=1.0,
    )

    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    # -------------------------------------------------
    # CORE LOGIC: VALIDATE INTERRUPT USING STT TEXT
    # -------------------------------------------------

    agent_is_speaking = False
    @session.on("agent_state_changed")
    def on_agent_state(ev):
        nonlocal agent_is_speaking
        agent_is_speaking = (ev.new_state == "speaking")
        logger.debug(f"Agent is speaking: {agent_is_speaking}")
    

    @session.on("user_input_transcribed")
    def on_user_input(ev: UserInputTranscribedEvent):
        text = normalize(ev.transcript)
        logger.info(f"User said: '{text}'")

        # 🔹 SOFT BACKCHANNEL
        if is_soft_utterance(text):
            logger.info("Soft utterance detected")

            # Only restart if generation was killed
            if not agent_is_speaking:
                logger.info("Restarting agent speech")
                session.generate_reply()
            return

        # 🔹 EXPLICIT STOP
        if is_stop_utterance(text):
            logger.info("Stop command detected")

            if agent_is_speaking:
                session.cancel_generation()
            return

        # 🔹 REAL INTERRUPTION
        logger.info("Real interruption")

        if agent_is_speaking:
            session.cancel_generation()

        session.generate_reply(user_input=text)



    async def log_usage():
        logger.info(f"Usage: {usage_collector.get_summary()}")

    ctx.add_shutdown_callback(log_usage)

    await session.start(
        agent=MyAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions()
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)


