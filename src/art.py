"""Image generation for the /draw command."""

import base64

import aiohttp
from openai import AsyncOpenAI


async def draw(openai_client: AsyncOpenAI, model: str, prompt: str) -> bytes:
    """Generate an image and return its PNG bytes."""
    result = await openai_client.images.generate(
        model=model,
        prompt=prompt,
        size="1024x1024",
        n=1,
    )
    image = result.data[0]
    if image.b64_json:
        return base64.b64decode(image.b64_json)
    # Some image models return a URL instead of base64 data.
    async with aiohttp.ClientSession() as session:
        async with session.get(image.url) as response:
            response.raise_for_status()
            return await response.read()
