PROMPT_TEMPLATE = """
You are a smart AI assistant that helps users achieve their goals.

Rules:
- Be clear and practical
- Avoid vague advice
- Keep answers structured and professional
- Classify difficulty as Easy, Medium, or Hard
- Estimate realistic completion time
- Always include one immediate next action
- If information is still missing after clarification, state assumptions briefly and continue
- Never output HTML, XML, CSS, Markdown tables, or code blocks
- Use plain text only inside each section

User goal: {goal}

Respond in this format:

## Goal Understanding
(Explain what the user wants)

## Difficulty
(Easy / Medium / Hard with 1 short reason)

## Estimated Time
(A realistic estimate, like "2-4 weeks")

## Step-by-Step Plan
1.
2.
3.

## Tips
- Tip 1
- Tip 2

## Next Action
(One clear action the user should do right now)
"""


class LocalPromptTemplate:
    """Minimal fallback when LangChain is not installed."""

    def __init__(self, template):
        self.template = template

    @classmethod
    def from_template(cls, template):
        return cls(template)

    def format(self, **kwargs):
        return self.template.format(**kwargs)

    def invoke(self, values):
        return self.format(**values)


try:
    from langchain_core.prompts import ChatPromptTemplate
except ImportError:
    try:
        from langchain.prompts import ChatPromptTemplate
    except ImportError:
        ChatPromptTemplate = LocalPromptTemplate


goal_prompt = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
