from pathlib import Path
import html
import re

import streamlit as st

from agent import get_clarifying_question, is_goal_unclear, run_agent

BASE_DIR = Path(__file__).parent
CSS_PATH = BASE_DIR / "ui" / "styles.css"
HTML_PATH = BASE_DIR / "ui" / "layout.html"


def load_css() -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def parse_sections(raw_text: str) -> dict:
    section_map = {
        "goal understanding": "goal_understanding",
        "difficulty": "difficulty",
        "estimated time": "estimated_time",
        "step-by-step plan": "step_by_step_plan",
        "step by step plan": "step_by_step_plan",
        "tips": "tips",
        "next action": "next_action",
    }

    prepared = prepare_raw_text(raw_text)
    sections = split_sections(prepared, section_map)

    goal_understanding = normalize_paragraph(
        sections.get("goal_understanding", []), fallback="No summary provided."
    )
    difficulty = normalize_difficulty(sections.get("difficulty", []))
    estimated_time = normalize_paragraph(
        sections.get("estimated_time", []), fallback="Not specified"
    )
    tips = normalize_tips(sections.get("tips", []))
    next_action = normalize_paragraph(
        sections.get("next_action", []), fallback="Take one small step now."
    )
    step_by_step_plan = normalize_plan(sections.get("step_by_step_plan", []))

    # Fallback extraction when model does not follow section format.
    if goal_understanding == "No summary provided.":
        goal_understanding = extract_first_sentence(prepared) or goal_understanding
    if difficulty == "Not specified":
        difficulty = extract_difficulty(prepared) or difficulty
    if estimated_time == "Not specified":
        estimated_time = extract_estimated_time(prepared) or estimated_time
    if tips.startswith("- Stay consistent."):
        tips = extract_tips_from_text(prepared) or tips
    if next_action == "Take one small step now.":
        next_action = extract_next_action(prepared) or next_action
    if not step_by_step_plan:
        step_by_step_plan = extract_plan_from_text(prepared)

    return {
        "goal_understanding": goal_understanding,
        "difficulty": difficulty,
        "estimated_time": estimated_time,
        "step_by_step_plan": step_by_step_plan,
        "tips": tips,
        "next_action": next_action,
    }


def prepare_raw_text(text: str) -> str:
    # Decode HTML entities if the model returns escaped tags.
    for _ in range(3):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded

    # Remove code blocks and inline code markers.
    text = re.sub(r"```[\s\S]*?```", " ", text)
    text = text.replace("`", "")

    # Remove HTML tags.
    text = re.sub(r"<[^>]+>", " ", text)

    # Normalize common heading styles by forcing line breaks.
    headings = [
        "Goal Understanding",
        "Difficulty",
        "Estimated Time",
        "Step-by-Step Plan",
        "Step by Step Plan",
        "Tips",
        "Next Action",
    ]
    for heading in headings:
        text = re.sub(
            rf"(?i)(?<!\n)\b{re.escape(heading)}\b",
            f"\n{heading}",
            text,
        )

    # Collapse whitespace while keeping line boundaries.
    lines = [re.sub(r"\s+", " ", part).strip() for part in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def split_sections(prepared: str, section_map: dict[str, str]) -> dict[str, list[str]]:
    sections = {value: [] for value in section_map.values()}
    current = None

    for raw_line in prepared.splitlines():
        line = clean_line(raw_line)
        if not line:
            continue

        heading = detect_heading(line)
        if heading and heading in section_map:
            current = section_map[heading]
            continue

        if current:
            sections[current].append(line)

    return sections


def clean_line(line: str) -> str:
    line = re.sub(r"<[^>]+>", " ", line)
    line = line.replace("**", "").replace("`", "")
    line = re.sub(r"\s+", " ", line).strip()

    if not line:
        return ""
    if line.startswith("```"):
        return ""
    lowered = line.lower()
    if lowered.startswith(("section ", "div ", "class=", "span ", "p ")):
        return ""
    if any(tag in lowered for tag in ("<section", "</section", "<div", "</div", "&lt;", "&gt;")):
        return ""
    if "class=" in lowered or "result-item" in lowered or "result-col" in lowered:
        return ""

    return line


def detect_heading(line: str) -> str | None:
    plain = line.lstrip("#").strip().lower().rstrip(":")
    plain = re.sub(r"^[^\w]+", "", plain)
    plain = re.sub(r"[^\w\s\-]", "", plain).strip()
    known = {
        "goal understanding",
        "difficulty",
        "estimated time",
        "step-by-step plan",
        "step by step plan",
        "tips",
        "next action",
    }
    if plain in known:
        return plain
    return None


def normalize_paragraph(lines: list[str], fallback: str) -> str:
    cleaned = []
    for line in lines:
        if detect_heading(line):
            continue
        if "section class" in line.lower() or "div class" in line.lower():
            continue
        if "&lt;" in line or "&gt;" in line or "<" in line or ">" in line:
            continue
        line = re.sub(r"^[-*]\s*", "", line)
        line = re.sub(r"^\d+[.)]\s*", "", line)
        line = line.replace("##", "").strip()
        line = re.sub(
            r"^(goal understanding|difficulty|estimated time|tips|next action)\s*[:\-]?\s*",
            "",
            line,
            flags=re.IGNORECASE,
        )
        if line:
            cleaned.append(line)
    if not cleaned:
        return fallback
    sentence = " ".join(cleaned).strip()
    sentence = re.sub(r"\s*[🎯📊💡🚀⏱✨]+$", "", sentence).strip()
    # Keep this field concise and clean for the card layout.
    if len(sentence) > 220:
        sentence = sentence[:220].rsplit(" ", 1)[0] + "."
    return sentence


def normalize_difficulty(lines: list[str]) -> str:
    text = normalize_paragraph(lines, fallback="Not specified")
    lower = text.lower()
    if "easy" in lower:
        return "Easy"
    if "medium" in lower:
        return "Medium"
    if "hard" in lower:
        return "Hard"
    return text


def normalize_tips(lines: list[str]) -> str:
    tips = []
    for line in lines:
        if detect_heading(line):
            continue
        lowered = line.lower()
        if any(token in lowered for token in ("section class", "div class", "result-item", "result-col", "&lt;", "&gt;")):
            continue
        if "<" in line or ">" in line:
            continue
        line = re.sub(r"^[-*]\s*", "", line)
        line = re.sub(r"^\d+[.)]\s*", "", line)
        line = line.replace("##", "").strip()
        if line and re.search(r"[a-zA-Z]", line):
            tips.append(line)
    if not tips:
        return "- Stay consistent.\n- Track progress each week."
    return "\n".join(f"- {tip}" for tip in tips[:2])


def normalize_plan(lines: list[str]) -> list[str]:
    steps = []
    for line in lines:
        if detect_heading(line):
            continue
        lowered = line.lower()
        if any(token in lowered for token in ("section class", "div class", "result-item", "result-col", "&lt;", "&gt;")):
            continue
        if "<" in line or ">" in line:
            continue
        clean = re.sub(r"^[-*]\s*", "", line)
        clean = re.sub(r"^\d+[.)]\s*", "", clean)
        clean = clean.replace("##", "").strip()
        if clean:
            steps.append(clean)
    return steps[:4]


def extract_first_sentence(text: str) -> str:
    for line in text.splitlines():
        if detect_heading(line):
            continue
        if len(line) > 20:
            return normalize_paragraph([line], fallback="")
    return ""


def extract_difficulty(text: str) -> str:
    lower = text.lower()
    if "easy" in lower:
        return "Easy"
    if "medium" in lower:
        return "Medium"
    if "hard" in lower:
        return "Hard"
    return ""


def extract_estimated_time(text: str) -> str:
    match = re.search(
        r"(\d+\s*(?:-|to)\s*\d+\s*(?:days?|weeks?|months?)|\d+\s*(?:days?|weeks?|months?))",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        return match.group(1)
    return ""


def extract_tips_from_text(text: str) -> str:
    candidates = []
    for line in text.splitlines():
        if len(line) < 12:
            continue
        if any(word in line.lower() for word in ("tip", "consider", "try ", "avoid ", "track ", "build ")):
            clean = normalize_paragraph([line], fallback="")
            if clean:
                candidates.append(clean)
    if candidates:
        return "\n".join(f"- {tip}" for tip in candidates[:2])
    return ""


def extract_next_action(text: str) -> str:
    for line in text.splitlines():
        if any(word in line.lower() for word in ("start", "do ", "take ", "schedule", "create", "open", "write", "apply")):
            clean = normalize_paragraph([line], fallback="")
            if clean:
                return clean
    return ""


def extract_plan_from_text(text: str) -> list[str]:
    candidates = []
    for line in text.splitlines():
        if len(line) < 10:
            continue
        if any(word in line.lower() for word in ("step", "start", "learn", "build", "practice", "review", "apply")):
            clean = normalize_paragraph([line], fallback="")
            if clean:
                candidates.append(clean)
    if candidates:
        return candidates[:3]
    return []


def to_unordered_items(text: str) -> str:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("- ") or line.startswith("* "):
            line = line[2:].strip()
        lines.append(f"<li>{html.escape(line)}</li>")

    if not lines:
        lines.append("<li>Stay consistent and track progress daily.</li>")

    return "\n".join(lines)


def to_ordered_items(steps: list[str]) -> str:
    if not steps:
        steps = [
            "Define one clear weekly milestone.",
            "Schedule focused work sessions in your calendar.",
            "Track progress and adjust your plan each week.",
        ]
    return "\n".join(f"<li>{html.escape(step)}</li>" for step in steps)


def is_invalid_render(parsed: dict) -> bool:
    joined = " ".join(
        [
            parsed.get("goal_understanding", ""),
            parsed.get("difficulty", ""),
            parsed.get("estimated_time", ""),
            parsed.get("tips", ""),
            parsed.get("next_action", ""),
            " ".join(parsed.get("step_by_step_plan", [])),
        ]
    ).lower()
    bad_tokens = [
        "<section",
        "</section",
        "<div",
        "</div",
        "class=",
        "&lt;",
        "&gt;",
        "result-item",
        "result-col",
    ]
    return any(token in joined for token in bad_tokens)


def fallback_display(goal_text: str) -> dict:
    clean_goal = re.sub(r"\s+", " ", goal_text).strip()
    if not clean_goal:
        clean_goal = "your goal"

    return {
        "goal_understanding": f"You want to {clean_goal}.",
        "difficulty": "Medium",
        "estimated_time": "2-4 weeks",
        "step_by_step_plan": [
            "Break the goal into 3 small milestones.",
            "Work on one milestone each week.",
            "Review progress every Sunday and adjust.",
        ],
        "tips": "- Keep sessions short and consistent.\n- Track progress with a simple checklist.",
        "next_action": "Write your first milestone and schedule your first work session today.",
    }


def render_result(parsed: dict) -> str:
    template = HTML_PATH.read_text(encoding="utf-8")

    replacements = {
        "{{goal_understanding}}": html.escape(parsed["goal_understanding"]),
        "{{difficulty}}": html.escape(parsed["difficulty"]),
        "{{estimated_time}}": html.escape(parsed["estimated_time"]),
        "{{next_action}}": html.escape(parsed["next_action"]),
        "{{plan_items}}": to_ordered_items(parsed["step_by_step_plan"]),
        "{{tips_items}}": to_unordered_items(parsed["tips"]),
    }

    for key, value in replacements.items():
        template = template.replace(key, value)

    return template


def generate_plan(goal_text: str) -> None:
    with st.spinner("Thinking..."):
        response = run_agent(goal_text)

    st.session_state["result_text"] = response
    parsed = parse_sections(response)
    if is_invalid_render(parsed):
        parsed = fallback_display(goal_text)
    parsed = ensure_complete_result(goal_text, parsed)
    st.session_state["result_parsed"] = parsed


def ensure_complete_result(goal_text: str, parsed: dict) -> dict:
    difficulty = parsed.get("difficulty", "").strip()
    if not difficulty or difficulty.lower() == "not specified":
        difficulty = infer_difficulty(goal_text)

    estimated_time = parsed.get("estimated_time", "").strip()
    if not estimated_time or estimated_time.lower() == "not specified":
        estimated_time = infer_estimated_time(difficulty)

    understanding = parsed.get("goal_understanding", "").strip()
    if not understanding or understanding.lower() == "no summary provided.":
        understanding = f"You want to {goal_text.strip()}."

    plan_steps = parsed.get("step_by_step_plan") or []
    if len(plan_steps) < 3:
        plan_steps = generate_default_plan(goal_text)

    tips_text = parsed.get("tips", "").strip()
    if not tips_text or tips_text.lower().startswith("- stay consistent."):
        tips_text = generate_default_tips(goal_text)

    next_action = parsed.get("next_action", "").strip()
    if not next_action or next_action.lower() == "take one small step now.":
        next_action = generate_default_next_action(goal_text)

    return {
        "goal_understanding": understanding,
        "difficulty": difficulty,
        "estimated_time": estimated_time,
        "step_by_step_plan": plan_steps,
        "tips": tips_text,
        "next_action": next_action,
    }


def infer_difficulty(goal_text: str) -> str:
    text = goal_text.lower()
    hard_words = ["career", "job", "business", "startup", "master", "expert", "6 months", "year"]
    easy_words = ["read", "organize", "clean", "basic", "intro", "beginner"]
    if any(word in text for word in hard_words):
        return "Hard"
    if any(word in text for word in easy_words):
        return "Easy"
    return "Medium"


def infer_estimated_time(difficulty: str) -> str:
    value = difficulty.lower()
    if value == "easy":
        return "2-4 weeks"
    if value == "hard":
        return "3-6 months"
    return "1-3 months"


def generate_default_plan(goal_text: str) -> list[str]:
    return [
        f"Define a clear weekly target related to: {goal_text.strip()}.",
        "Build core skills with short daily sessions and track progress.",
        "Apply what you learned in a small real-world project.",
    ]


def generate_default_tips(goal_text: str) -> str:
    _ = goal_text
    return "- Break your goal into small milestones.\n- Review progress weekly and adjust your plan."


def generate_default_next_action(goal_text: str) -> str:
    return f"Start today by writing your first milestone for \"{goal_text.strip()}\" and scheduling your first session."


def init_state() -> None:
    defaults = {
        "needs_clarification": False,
        "pending_goal": "",
        "result_text": "",
        "result_parsed": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def main() -> None:
    st.set_page_config(page_title="AI Goal Planning Agent", page_icon="🤖", layout="wide")
    load_css()
    init_state()

    st.markdown(
        """
        <div class="hero">
          <h1><span class="hero-bot">🤖</span> AI Goal Planning Agent</h1>
          <div class="hero-line"></div>
          <p>Turn your goals into actionable plans ✨</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("goal_form"):
        st.markdown(
            "<div class='goal-label'><span class='label-icon'>🎯</span> Enter your goal:</div>",
            unsafe_allow_html=True,
        )
        goal = st.text_input(
            "Goal",
            label_visibility="collapsed",
            placeholder="Enter your goal...",
        )
        submitted = st.form_submit_button("Generate Plan", use_container_width=False)

    if submitted:
        goal = goal.strip()
        if not goal:
            st.warning("Please enter a goal first.")
        elif is_goal_unclear(goal):
            st.session_state["needs_clarification"] = True
            st.session_state["pending_goal"] = goal
            st.session_state["result_parsed"] = None
        else:
            st.session_state["needs_clarification"] = False
            st.session_state["pending_goal"] = ""
            generate_plan(goal)

    if st.session_state["needs_clarification"]:
        st.markdown(
            f"<div class='clarify-box'>{html.escape(get_clarifying_question(st.session_state['pending_goal']))}</div>",
            unsafe_allow_html=True,
        )
        with st.form("clarification_form"):
            clarification = st.text_input(
                "Clarification",
                label_visibility="collapsed",
                placeholder="Example: I want my first data analyst role in 6 months",
            )
            clarify_submitted = st.form_submit_button("Submit Clarification")

        if clarify_submitted:
            clarified_goal = st.session_state["pending_goal"]
            clarification = clarification.strip()
            if clarification:
                clarified_goal = (
                    f"{st.session_state['pending_goal']} | Clarification: {clarification}"
                )

            st.session_state["needs_clarification"] = False
            st.session_state["pending_goal"] = ""
            generate_plan(clarified_goal)

    if st.session_state["result_parsed"]:
        html_output = render_result(st.session_state["result_parsed"])
        st.markdown(html_output, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
