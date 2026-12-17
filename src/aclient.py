"""Discord client and per-channel conversation state."""

import asyncio
import os
from dataclasses import dataclass, field

import discord
from discord import app_commands
from openai import AsyncOpenAI

from src import log, personas, responses

logger = log.setup_logger(__name__)

# Conversation turns (user + assistant pairs) kept per channel.
# Older turns are dropped so context and cost stay bounded.
MAX_HISTORY_TURNS = 10


@dataclass
class ChannelState:
    """Everything the bot remembers about one channel."""

    persona: str = personas.DEFAULT_PERSONA
    model: str = ""
    history: list[dict] = field(default_factory=list)
    replying_all: bool = False
    private: bool = False
    # Serializes requests in this channel so concurrent messages queue
    # instead of colliding (the old reply-all crash).
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class PersonaClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.activity = discord.Activity(
            type=discord.ActivityType.listening, name="the Lazy Scranton rap"
        )
        self.openai = AsyncOpenAI()  # reads OPENAI_API_KEY from the environment
        self.default_model = os.getenv("GPT_ENGINE", "gpt-4o-mini")
        self.image_model = os.getenv("IMAGE_MODEL", "gpt-image-1")
        self.states: dict[int, ChannelState] = {}

    def state_for(self, channel_id: int) -> ChannelState:
        """Return the state for a channel, creating it on first use."""
        state = self.states.get(channel_id)
        if state is None:
            state = ChannelState(model=self.default_model)
            self.states[channel_id] = state
        return state

    async def ask(self, state: ChannelState, user_message: str) -> str:
        """Ask the model as the channel's persona and record the exchange.

        Callers should hold ``state.lock`` so a channel's turns stay in order.
        """
        messages = [
            {"role": "system", "content": personas.PERSONAS[state.persona]},
            *state.history,
            {"role": "user", "content": user_message},
        ]
        reply = await responses.get_response(self.openai, state.model, messages)
        state.history.append({"role": "user", "content": user_message})
        state.history.append({"role": "assistant", "content": reply})
        state.history = state.history[-(MAX_HISTORY_TURNS * 2):]
        return reply


client = PersonaClient()
