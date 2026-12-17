# GPTPersona-Bot

### Persona-impersonating Discord bot

A Discord bot that chats in character. Pick a persona and it stays in
character, remembering the conversation in that channel. Each channel gets
its own persona, history, and settings, so the bot can be Dwight in one
server and Butters in another at the same time.

## Personas

* `Robert California` — the man himself
* `Lizard King` — Robert, evolved
* `Dwight Schrute` — beet farmer, paper salesman
* `Butters Stotch` — the default
* `Frank Reynolds`
* `Jack Sparrow`
* `Socrates`
* `Sheldon Cooper`
* `Sigma` — epic storyteller
* `chatGPT` — plain assistant, no persona

Persona prompts live in `src/personas.py`; add your own there and add a
matching choice to the `/switchpersona` command in `src/bot.py`.

## Commands

* `/chat [message]` — chat with the current persona
* `/switchpersona [persona]` — switch persona (clears that channel's history;
  also renames the bot in the server to match, if it has permission).
  `random` picks one for you.
* `/replyall` — toggle replying to every message in the channel. Requests
  queue per channel, so a busy channel won't crash it. Note: every message
  costs an API call in this mode.
* `/private` / `/public` — replies visible only to you, or to the channel
* `/reset` — clear the channel's conversation history (keeps the persona)
* `/chat-model` — switch between GPT-4o mini and GPT-4o for the channel
* `/draw [prompt]` — generate an image
* `/help` — command list

Conversation history is capped at the last 10 exchanges per channel to keep
context and cost bounded.

## Setup

Requirements: Python 3.10+, a Discord bot token, and an OpenAI API key.

1. **Create the Discord bot.** In the
   [Discord Developer Portal](https://discord.com/developers/applications),
   create an application, add a bot, and copy its token. Under the bot's
   settings, enable the **Message Content Intent** (needed for `/replyall`).
   Invite the bot to your server with the `bot` and `applications.commands`
   scopes.
2. **Get an OpenAI API key** at https://platform.openai.com/api-keys.
3. **Configure.** Copy `.env.example` to `.env` and fill in
   `DISCORD_BOT_TOKEN` and `OPENAI_API_KEY`. Optionally set `GPT_ENGINE`
   (default `gpt-4o-mini`), `IMAGE_MODEL` (default `gpt-image-1`), and
   `DISCORD_CHANNEL_ID` (a channel where the bot greets in character on
   startup).
4. **Install and run:**

   ```bash
   pip install -r requirements.txt
   python main.py
   ```

   Or with Docker:

   ```bash
   docker compose up -d --build
   ```

## Notes

* State is in memory only; restarting the bot resets personas and history.
* Costs are per API call. `gpt-4o-mini` is the cheap default; `/replyall`
  in a busy channel adds up fastest.
* Please report bugs!
