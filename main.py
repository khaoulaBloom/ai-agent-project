from agent import run_agent, is_goal_unclear, get_clarifying_question
from memory import save_goal, get_last_goal


def main():
    print("=== AI Goal Planning Agent ===\n")

    last_goal = get_last_goal()
    if last_goal:
        print(f"Last goal: {last_goal}\n")

    goal = input("Enter your goal: ")
    final_goal = goal

    if is_goal_unclear(goal):
        question = get_clarifying_question(goal)
        print(f"\n{question}")
        clarification = input("Your answer: ").strip()
        if clarification:
            final_goal = f"{goal.strip()} | Clarification: {clarification}"

    save_goal(final_goal)
    print("\nThinking...\n")

    result = run_agent(final_goal)

    print("=== Your Plan ===\n")
    print(result)


if __name__ == "__main__":
    main()
