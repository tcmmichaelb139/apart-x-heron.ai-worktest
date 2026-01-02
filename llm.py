import os
import json
import logging
import re
from typing import Optional, List

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


logging.getLogger("openai").setLevel(logging.ERROR)
logging.getLogger("httpx").setLevel(logging.ERROR)
logging.getLogger("google_genai").setLevel(logging.ERROR)


def load_prompt(filename: str, prompt_dir: Optional[str] = None) -> str:
    """
    Loads a prompt from a file.
    ---------------------------

    1. If `filename` is an absolute path, it uses that directly.
    2. If `filename` has a directory, it uses it directly.
    3. If `prompt_dir` is provided, it combines `prompt_dir` with `filename`.
    4. If none of the above, it defaults to a "prompts" directory relative to the current file's directory.
    """
    if os.path.isabs(filename):
        prompt_path = filename
    elif os.path.dirname(filename):
        prompt_path = filename
    elif prompt_dir:
        prompt_path = os.path.join(prompt_dir, filename)
    else:
        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", filename)

    try:
        with open(prompt_path, "r", encoding="utf-8") as file:
            return file.read().strip()
    except FileNotFoundError:
        logger.warning(
            f"Prompt file '{filename}' not found in directory '{prompt_dir}'."
        )

        return ""


class BaseModelClient:
    """
    Base interface for LLM clients
    Each must provide:
     - generate_response(prompt: str, **kwargs) -> str
     - TODO
    """

    def __init__(
        self,
        model_name: str,
        system_prompt_name: str = None,
        prompt_dir: Optional[str] = None,
    ):
        self.model_name = model_name
        self.client = None
        self.max_tokens = 16384
        self.prompt_dir = prompt_dir
        self.system_prompt = load_prompt(system_prompt_name, self.prompt_dir)

    def set_system_prompt(self, system_prompt: str):
        """
        Sets the system prompt
        """

        if not system_prompt:
            raise ValueError("System prompt cannot be empty.")

        self.system_prompt = system_prompt

    async def generate_response(self, prompt: str) -> str:
        """
        Returns the raw response generated from the LLM
        Subclasses override this
        """
        raise NotImplementedError("This method should be implemented by subclasses.")


class OpenRouterClient(BaseModelClient):
    """
    Client interface for OpenRouter API
    """

    def __init__(
        self,
        model_name: str = "deepseek/deepseek-r1-0528:free",
        system_prompt_name: str = None,
        prompt_dir: Optional[str] = None,
    ):
        super().__init__(model_name, system_prompt_name, prompt_dir)

        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is not set.")

        self.model_name = model_name
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )

    async def generate_response(self, prompt: str, temperature: float = 0.0) -> str:
        """
        Generates a response from the OpenRouter API using the specified model.
        """

        for _ in range(3):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=temperature,
                    max_tokens=self.max_tokens,
                )

                if not response.choices:
                    logger.warning(
                        f"[{self.model_name}] No choices returned in response."
                    )
                    return ""

                logger.debug(f"[{self.model_name}] Response: {response}")

                content = response.choices[0].message.content.strip()

                if not content:
                    logger.warning(
                        f"[{self.model_name}] Empty content returned in response."
                    )
                    return ""

                return content

            except Exception as e:
                logger.error(f"Error generating response: {e}")
                continue

        logger.error(f"[{self.model_name}] Failed to generate response after retries.")
        return ""


def load_model_client(
    model_name: str, prompt_dir: Optional[str] = None
) -> BaseModelClient:
    """
    Loads a model client based on the model name.
    """

    return OpenRouterClient(model_name=model_name, prompt_dir=prompt_dir)
