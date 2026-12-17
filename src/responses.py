"""OpenAI chat calls for GPTPersona-Bot."""

from openai import AsyncOpenAI


async def get_response(
    openai_client: AsyncOpenAI, model: str, messages: list[dict]
) -> str:
    """Send a chat completion request and return the reply text."""
    completion = await openai_client.chat.completions.create(
        model=model,
        messages=messages,
    )
    return completion.choices[0].message.content or ""
