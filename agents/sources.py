"""Official pages and the current models each watcher looks for.

The watcher still has to find every field on the page. This list is the
search target, not the published catalog.
"""

COMPANIES = [
    {
        "id": "openai",
        "name": "OpenAI",
        "agent": "OpenAI watcher",
        "pages": [
            "https://developers.openai.com/api/docs/models",
            "https://developers.openai.com/api/docs/models/compare",
        ],
        "models": [
            {"name": "GPT-6.3 Astra", "api_id": "gpt-6.3-astra", "family": "GPT-6",
             "best_for": "Hardest projects, complex reasoning, and coding"},
            {"name": "GPT-6.2 Sol", "api_id": "gpt-6.2-sol", "family": "GPT-6",
             "best_for": "Everyday work, coding, and agents at scale"},
            {"name": "GPT-6.1 Terra", "api_id": "gpt-6.1-terra", "family": "GPT-6",
             "best_for": "Visual reasoning, computer use, and writing"},
            {"name": "GPT-6 Luna", "api_id": "gpt-6-luna", "family": "GPT-6",
             "best_for": "Cost-sensitive, high-volume tasks"},
        ],
    },
    {
        "id": "anthropic",
        "name": "Anthropic",
        "agent": "Anthropic watcher",
        "pages": [
            "https://docs.anthropic.com/en/docs/about-claude/models",
        ],
        "models": [
            {"name": "Claude Fable 5.2", "api_id": "claude-fable-5-2", "family": "Claude 5",
             "best_for": "Demanding reasoning and long-horizon agent work"},
            {"name": "Claude Opus 5.6", "api_id": "claude-opus-5-6", "family": "Claude 5",
             "best_for": "Long-running agentic coding and knowledge work"},
            {"name": "Claude Sonnet 5.6", "api_id": "claude-sonnet-5-6", "family": "Claude 5",
             "best_for": "Speed and intelligence together"},
            {"name": "Claude Haiku 5.5", "api_id": "claude-haiku-5-5", "family": "Claude 5",
             "best_for": "High-volume, latency-sensitive tasks"},
        ],
    },
    {
        "id": "google",
        "name": "Google",
        "agent": "Google watcher",
        "pages": [
            "https://ai.google.dev/gemini-api/docs/models",
            "https://ai.google.dev/gemini-api/docs/pricing",
        ],
        "models": [
            {"name": "Gemini Carbon", "api_id": "gemini-4-carbon", "family": "Gemini 4",
             "best_for": "Complex software engineering, science, and long reasoning"},
            {"name": "Gemini Neon", "api_id": "gemini-4-neon", "family": "Gemini 4",
             "best_for": "Frontier intelligence with fast task completion"},
            {"name": "Gemini Helium", "api_id": "gemini-helium", "family": "Gemini 4",
             "best_for": "High-volume workloads and everyday tasks"},
        ],
    },
    {
        "id": "xai",
        "name": "xAI",
        "agent": "xAI watcher",
        "pages": [
            "https://docs.x.ai/docs/models",
        ],
        "models": [
            {"name": "Grok 4.7", "api_id": "grok-4.7", "family": "Grok 4",
             "best_for": "Code, chat, and agentic tool calling"},
        ],
    },
]
