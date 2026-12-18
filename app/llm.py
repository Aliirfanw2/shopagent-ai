"""Lazy provider creation permits startup without a model credential."""

import os
from functools import lru_cache


@lru_cache(maxsize=1)
def get_llm():
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        temperature=0,
        timeout=20,
        max_retries=0,
        max_tokens=512,
        api_key=os.getenv("GROQ_API_KEY"),
    )
