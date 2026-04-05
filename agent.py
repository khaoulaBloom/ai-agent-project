from prompts import goal_prompt

try:
    from langchain_community.chat_models import ChatOllama
except ImportError:
    ChatOllama = None

llm = ChatOllama(model="llama3", temperature=0.7) if ChatOllama else None


def is_goal_unclear(goal):
    text = goal.strip().lower()
    vague_phrases = [
        "be successful",
        "improve my life",
        "get better",
        "start something",
        "be rich",
        "be happy",
        "learn more",
        "do better",
    ]

    if len(text) < 12:
        return True
    if any(phrase in text for phrase in vague_phrases):
        return True

    strong_action_words = [
        "build",
        "learn",
        "launch",
        "create",
        "finish",
        "prepare",
        "apply",
        "exercise",
        "study",
        "write",
        "start",
    ]
    has_action_word = any(word in text for word in strong_action_words)

    return not has_action_word


def get_clarifying_question(goal):
    return (
        "Before I build your plan: what is your exact target outcome and your "
        "deadline for this goal?"
    )


def run_agent(goal):
    if llm is None:
        raise RuntimeError(
            "Missing dependency: langchain-community. "
            "Install with: pip install langchain-community"
        )

    try:
        # Works when goal_prompt is a real LangChain prompt template.
        chain = goal_prompt | llm
        response = chain.invoke({"goal": goal})
    except Exception:
        # Fallback path for local prompt template.
        prompt_text = goal_prompt.invoke({"goal": goal})
        response = llm.invoke(prompt_text)

    return getattr(response, "content", str(response))
