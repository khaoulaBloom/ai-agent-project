# AI Goal Planning Agent

A beginner-friendly AI goal-planning project built with:
- Python
- Ollama (local Llama model)
- Streamlit (web UI)

The app helps users turn goals into clear action plans with:
- Goal Understanding
- Difficulty (Easy / Medium / Hard)
- Estimated Time
- Step-by-Step Plan
- Tips
- Next Action

It also asks **one clarifying question** when the goal is too broad or unclear.

## Features

- Local LLM workflow with Ollama (`llama3`)
- Prompt-based planning with structured output
- Clarification flow before planning (when needed)
- Clean result rendering with section parsing and fallback safety
- Portfolio-style pink UI inspired by your design reference

## Project Structure

- `streamlit_app.py` - Streamlit app entrypoint, parsing, and UI rendering logic
- `agent.py` - Ollama + agent behavior
- `prompts.py` - Prompt template and response format rules
- `memory.py` - Simple in-memory goal storage
- `main.py` - CLI version
- `ui/layout.html` - Result card HTML template
- `ui/styles.css` - App styling
- `.streamlit/config.toml` - Streamlit theme config

## Requirements

- Python 3.11+
- Ollama installed and running locally
- Llama model available in Ollama (default: `llama3`)

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the App (Streamlit)

```bash
streamlit run streamlit_app.py
```

If you use the local virtual environment in this repo:

```bash
.venv/bin/streamlit run streamlit_app.py
```

Then open:
- `http://localhost:8501`

## Run the CLI Version

```bash
python main.py
```

## Notes

- This project is intentionally simple and beginner-friendly.
- It keeps the core architecture local (no OpenAI API).
- If the model output is malformed, the app applies fallback logic to keep the result clean.

## Example Output Sections

1. Goal Understanding
2. Difficulty
3. Estimated Time
4. Step-by-Step Plan
5. Tips
6. Next Action


