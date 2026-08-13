MAX_RESUME_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}

ALLOWED_RESUME_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

DEFAULT_JOB_SEARCH_TERM = "Java Backend Developer"
DEFAULT_JOB_LOCATION = "India"

JOB_STATUSES = ("NEW", "APPLIED", "INTERVIEW", "OFFER", "REJECTED")

PROVIDER_MODELS = {
    "gemini": [
        "gemini-2.5-flash",
        "gemini-2.5-pro",
    ],
    "openai": [
        "gpt-4.1-mini",
        "gpt-4.1",
    ],
    "anthropic": [
        "claude-sonnet-4-20250514",
    ],
    "groq": [
        "llama-3.3-70b-versatile",
        "qwen-qwq-32b",
    ],
    "nvidia": [
        "nvidia/nemotron-3-ultra-550b-a55b",
        "nvidia/nemotron-3-super-120b-a12b",
        "nvidia/nemotron-3-nano-30b-a3b",
    ],
    "ollama": [
        "llama3.2",
        "qwen2.5",
        "mistral",
    ],
}