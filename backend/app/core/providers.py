from enum import Enum


class Provider(str, Enum):
    """
    Supported LLM providers.
    """

    GEMINI = "gemini"

    GROQ = "groq"

    OLLAMA = "ollama"

    OPENAI = "openai"

    ANTHROPIC = "anthropic"

    DEEPSEEK = "deepseek"

    LOCAL = "local"


SUPPORTED_PROVIDERS = {
    Provider.GEMINI,
    Provider.GROQ,
    Provider.OLLAMA,
    Provider.OPENAI,
    Provider.ANTHROPIC,
    Provider.DEEPSEEK,
    Provider.LOCAL,
}