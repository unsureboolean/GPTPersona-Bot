"""Slash commands and message handling for GPTPersona-Bot."""

import io
import os
import random

import discord
from discord import app_commands
from openai import BadRequestError

from src import art, log, persona_settings, personas
from src.aclient import client

logger = log.setup_logger(__name__)

DISCORD_CHAR_LIMIT = 1900  # Discord caps messages at 2000 characters


def chunk_message(text: str, limit: int = DISCORD_CHAR_LIMIT) -> list[str]:
    """Split a reply into Discord-sized chunks, keeping code fences balanced."""
    if len(text) <= limit:
        return [text]
    chunks = []
    remaining = text
    while len(remaining) > limit:
        split_at = remaining.rfind("\n", 0, limit)
        if split_at < limit // 2:
            split_at = limit
        chunk, remaining = remaining[:split_at], remaining[split_at:].lstrip("\n")
        if chunk.count("```") % 2 == 1:
            chunk += "\n```"
            remaining = "```\n" + remaining
        chunks.append(chunk)
    if remaining:
        chunks.append(remaining)
    return chunks


async def send_chunked(send, text: str) -> None:
    for chunk in chunk_message(text):
        await send(chunk)


def run_discord_bot() -> None:
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "DISCORD_BOT_TOKEN is not set. Copy .env.example to .env and fill it in."
        )

    @client.event
    async def on_ready():
        await client.tree.sync()
        logger.info(f"{client.user} is now running!")
        channel_id = os.getenv("DISCORD_CHANNEL_ID")
        if channel_id:
            channel = client.get_channel(int(channel_id))
            if channel is not None:
                state = client.state_for(channel.id)
                async with state.lock:
                    greeting = await client.ask(
                        state, "Introduce yourself to the channel in character."
                    )
                await send_chunked(channel.send, greeting)

    @client.tree.command(
        name="chat", description="Chat with the bot (when /replyall is toggled off)"
    )
    async def chat(interaction: discord.Interaction, *, message: str):
        state = client.state_for(interaction.channel_id)
        if state.replying_all:
            await interaction.response.send_message(
                "> **My friend, it seems I'm already broadcasting to the masses.**"
            )
            logger.warning("/chat was used in replyAll mode")
            return
        await interaction.response.defer(ephemeral=state.private)
        logger.info(f"{interaction.user} : /chat [{message}] in ({interaction.channel})")
        async with state.lock:
            try:
                reply = await client.ask(state, message)
            except Exception as e:
                logger.exception(f"Error while chatting: {e}")
                await interaction.followup.send(
                    "> **Something went wrong, please try again later!**",
                    ephemeral=state.private,
                )
                return
            header = f"> **{message}** - {interaction.user.mention} ({state.model})\n\n"
            await send_chunked(
                lambda text: interaction.followup.send(text, ephemeral=state.private),
                header + reply,
            )

    @client.tree.command(name="private", description="A private chat with Robert :kiss:")
    async def private(interaction: discord.Interaction):
        state = client.state_for(interaction.channel_id)
        if not state.private:
            state.private = True
            logger.warning("Switch to a private chat with Robert")
            await interaction.response.send_message(
                "> **Robert says: My friend, I believe it is best to keep certain "
                "conversations between two consenting individuals. The response "
                "shall be conveyed through a private message.**"
            )
        else:
            await interaction.response.send_message(
                "> **Robert says: My friend, it seems you're already cloaked in "
                "secrecy. But if you're feeling brave and want to emerge from "
                "the shadows, simply type /public and let the world see what "
                "you're made of.**"
            )

    @client.tree.command(name="public", description="Open responses to the channel")
    async def public(interaction: discord.Interaction):
        state = client.state_for(interaction.channel_id)
        if state.private:
            state.private = False
            logger.warning("Give Robert public access")
            await interaction.response.send_message(
                "> **My friend, the next move is clear - the response must be "
                "sent directly to the channel. But fear not, for if you wish "
                "to retreat to the private realm, simply invoke the command "
                "/private.**"
            )
        else:
            await interaction.response.send_message(
                "> **My friend, it appears that my current state is already "
                "quite exposed.**"
            )

    @client.tree.command(
        name="replyall", description="Empowers the man, the myth, the legend"
    )
    async def replyall(interaction: discord.Interaction):
        state = client.state_for(interaction.channel_id)
        state.replying_all = not state.replying_all
        if state.replying_all:
            logger.warning("Switch to replyAll mode")
            await interaction.response.send_message("> **Get the conversation rolling.**")
        else:
            logger.warning("Switch to normal mode")
            await interaction.response.send_message(
                "> **You may have banished me, but I will return...**"
            )

    @client.tree.command(name="chat-model", description="Change chat model")
    @app_commands.choices(
        choices=[
            app_commands.Choice(name="GPT-4o mini (fast, cheap)", value="gpt-4o-mini"),
            app_commands.Choice(name="GPT-4o (smarter)", value="gpt-4o"),
        ]
    )
    async def chat_model(
        interaction: discord.Interaction, choices: app_commands.Choice[str]
    ):
        state = client.state_for(interaction.channel_id)
        state.model = choices.value
        logger.warning(f"Switch to {state.model} model")
        await interaction.response.send_message(f"> **{state.model} model active.**")

    @client.tree.command(name="reset", description="Clear conversation history")
    async def reset(interaction: discord.Interaction):
        state = client.state_for(interaction.channel_id)
        async with state.lock:
            state.history.clear()
        logger.warning("Conversation history reset")
        await interaction.response.send_message("> **Ahh... a new start.**")

    @client.tree.command(name="help", description="Robert's essence, distilled")
    async def help_command(interaction: discord.Interaction):
        persona_list = "\n".join(f"> `{name}`" for name in personas.PERSONAS)
        await interaction.response.send_message(
            ":lizard: **BASIC COMMANDS**\n\n"
            "> **/chat `[message]`** *Chat with the current persona*\n"
            "> **/switchpersona `[persona]`** *Switch persona (clears history)*\n"
            f"{persona_list}\n"
            "> `random` *Picks a random persona*\n\n"
            "> **/replyall** *Toggle replying to every message in this channel*\n"
            "> **/private** *Replies only visible to you*\n"
            "> **/public** *Replies visible to the channel*\n"
            "> **/reset** *Clear conversation history*\n"
            "> **/chat-model** *Switch chat model*\n"
            "> **/draw `[prompt]`** *Generate an image*"
        )
        logger.info("Someone needs help!")

    @client.tree.command(name="draw", description="Generate an image")
    async def draw(interaction: discord.Interaction, *, prompt: str):
        state = client.state_for(interaction.channel_id)
        logger.info(f"{interaction.user} : /draw [{prompt}] in ({interaction.channel})")
        await interaction.response.defer(thinking=True, ephemeral=state.private)
        try:
            image_bytes = await art.draw(client.openai, client.image_model, prompt)
        except BadRequestError:
            await interaction.followup.send(
                "> **No no no...**", ephemeral=state.private
            )
            logger.info(f"{interaction.user} made an inappropriate request!")
            return
        except Exception as e:
            logger.exception(f"Error while generating image: {e}")
            await interaction.followup.send(
                "> **ERROR: Something went wrong**", ephemeral=state.private
            )
            return
        file = discord.File(io.BytesIO(image_bytes), filename="image.png")
        embed = discord.Embed(
            title=f"> **{prompt}** - {interaction.user.mention}"
        )
        embed.set_image(url="attachment://image.png")
        await interaction.followup.send(
            file=file, embed=embed, ephemeral=state.private
        )

    @client.tree.command(name="switchpersona", description="Want to change it up a little?")
    @app_commands.choices(
        persona=[
            app_commands.Choice(name="Robert California", value="Robert California"),
            app_commands.Choice(name="Lizard King", value="Lizard King"),
            app_commands.Choice(name="Standard ChatGPT", value="chatGPT"),
            app_commands.Choice(name="Sigma, the Storyteller", value="Sigma"),
            app_commands.Choice(name="Jack Sparrow", value="Jack Sparrow"),
            app_commands.Choice(name="Socrates", value="Socrates"),
            app_commands.Choice(name="Sheldon Cooper", value="Sheldon Cooper"),
            app_commands.Choice(name="Frank Reynolds", value="Frank Reynolds"),
            app_commands.Choice(name="Butters Stotch", value="Butters Stotch"),
            app_commands.Choice(name="Dwight Schrute", value="Dwight Schrute"),
            app_commands.Choice(name="Random", value="random"),
        ]
    )
    async def switchpersona(
        interaction: discord.Interaction, persona: app_commands.Choice[str]
    ):
        state = client.state_for(interaction.channel_id)
        chosen = persona.value
        if chosen == "random":
            chosen = random.choice(list(personas.PERSONAS))
        logger.info(
            f"{interaction.user} : '/switchpersona [{chosen}]' ({interaction.channel})"
        )
        if chosen == state.persona:
            await interaction.response.send_message(
                f"> **Already set to `{chosen}` persona**"
            )
            return
        async with state.lock:
            state.persona = chosen
            state.history.clear()
        # Best-effort: rename the bot in this server to match the persona.
        nickname = persona_settings.PERSONA_SETTINGS.get(chosen, {}).get("nickname")
        if nickname and interaction.guild is not None and interaction.guild.me is not None:
            try:
                await interaction.guild.me.edit(nick=nickname)
            except discord.HTTPException:
                pass  # Missing permission; the persona still switched.
        await interaction.response.send_message(
            f"> **Switched to `{chosen}` persona**"
        )

    @client.event
    async def on_message(message: discord.Message):
        if message.author == client.user or message.author.bot:
            return
        state = client.state_for(message.channel.id)
        if not state.replying_all:
            return
        logger.info(f"{message.author} : '{message.content}' ({message.channel})")
        async with state.lock:
            try:
                reply = await client.ask(state, message.content)
            except Exception as e:
                logger.exception(f"Error while replying: {e}")
                await message.channel.send(
                    "> **Something went wrong, please try again later!**"
                )
                return
            await send_chunked(message.channel.send, reply)

    client.run(token)
