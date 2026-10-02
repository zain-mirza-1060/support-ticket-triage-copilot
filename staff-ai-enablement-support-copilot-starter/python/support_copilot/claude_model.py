"""Claude API integration for production LLM usage."""

from __future__ import annotations

import os
from typing import Protocol

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

from .types import ModelResponse


class LanguageModel(Protocol):
    """Protocol for language model implementations."""

    async def generate(self, system: str, prompt: str) -> ModelResponse:
        """Generate a response from the model."""
        ...


class ClaudeModel:
    """
    Production language model using Anthropic's Claude API.

    Requires:
    - anthropic package: pip install anthropic
    - ANTHROPIC_API_KEY environment variable
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize Claude model.

        Args:
            api_key: Anthropic API key. If None, reads from ANTHROPIC_API_KEY env var.

        Raises:
            ImportError: If anthropic package not installed
            ValueError: If no API key provided
        """
        if not ANTHROPIC_AVAILABLE:
            raise ImportError(
                "anthropic package not installed. Install with: pip install anthropic"
            )

        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "No API key provided. Set ANTHROPIC_API_KEY environment variable or pass api_key parameter."
            )

        # Initialize client
        self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        self.model = "claude-3-5-sonnet-20241022"  # Latest Claude 3.5 Sonnet

    async def generate(self, system: str, prompt: str) -> ModelResponse:
        """
        Generate a response using Claude API.

        Args:
            system: System prompt (role/instructions)
            prompt: User prompt (actual query)

        Returns:
            ModelResponse with generated text
        """
        try:
            message = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                temperature=0.3,  # Lower temperature for more consistent decisions
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )

            # Extract text from response
            text = message.content[0].text

            return ModelResponse(
                text=text,
                model=self.model,
                input_characters=len(system) + len(prompt),
            )

        except anthropic.APIError as e:
            # Handle API errors gracefully
            return ModelResponse(
                text=f"API Error: {str(e)}",
                model=self.model,
                input_characters=len(system) + len(prompt),
            )


class OpenAIModel:
    """
    Alternative: OpenAI GPT-4 integration.

    Requires:
    - openai package: pip install openai
    - OPENAI_API_KEY environment variable
    """

    def __init__(self, api_key: str | None = None):
        """
        Initialize OpenAI model.

        Args:
            api_key: OpenAI API key. If None, reads from OPENAI_API_KEY env var.

        Raises:
            ImportError: If openai package not installed
            ValueError: If no API key provided
        """
        try:
            import openai
        except ImportError:
            raise ImportError(
                "openai package not installed. Install with: pip install openai"
            )

        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "No API key provided. Set OPENAI_API_KEY environment variable or pass api_key parameter."
            )

        # Initialize client
        self.client = openai.AsyncOpenAI(api_key=self.api_key)
        self.model = "gpt-4-turbo-preview"

    async def generate(self, system: str, prompt: str) -> ModelResponse:
        """
        Generate a response using OpenAI API.

        Args:
            system: System prompt (role/instructions)
            prompt: User prompt (actual query)

        Returns:
            ModelResponse with generated text
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.3,
                max_tokens=1024,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            )

            text = response.choices[0].message.content or ""

            return ModelResponse(
                text=text,
                model=self.model,
                input_characters=len(system) + len(prompt),
            )

        except Exception as e:
            return ModelResponse(
                text=f"API Error: {str(e)}",
                model=self.model,
                input_characters=len(system) + len(prompt),
            )
