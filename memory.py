memory_store = {}

def save_goal(goal):
    memory_store["last_goal"] = goal

def get_last_goal():
    return memory_store.get("last_goal", None)