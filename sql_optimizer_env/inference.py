from fastapi import FastAPI
from pydantic import BaseModel
import os
import json
import warnings
import sys
from env import SQLOptimizerEnv
from baseline import BaselineAgent

warnings.filterwarnings('ignore')

app = FastAPI()

# Global env for stateful step/state endpoints
_env = SQLOptimizerEnv()
_agent = BaselineAgent()

# ── Pydantic models (typed per OpenEnv spec) ──────────────────────────────────

class QueryInput(BaseModel):
    query: str

class ActionInput(BaseModel):
    action: str

class Observation(BaseModel):
    sql: str
    schema: dict
    indexes: list
    action_history: list
    previous_cost: float

class StepResult(BaseModel):
    observation: Observation
    reward: float
    done: bool
    info: dict

# ── Core inference logic ───────────────────────────────────────────────────────

def run_inference(query_or_task_file: str) -> dict:
    env = SQLOptimizerEnv()

    if os.path.isfile(query_or_task_file) and query_or_task_file.endswith(".json"):
        with open(query_or_task_file, 'r') as f:
            task_data = json.load(f)
            initial_sql = task_data.get("query", "")
    else:
        initial_sql = query_or_task_file

    state = env.reset(initial_sql)
    agent = BaselineAgent()

    max_steps = 3
    step_num = 0
    final_reward = 0.0

    # ── Structured stdout logging (required format) ────────────────────────────
    print(json.dumps({
        "type": "[START]",
        "task": initial_sql,
        "agent": "BaselineAgent",
        "max_steps": max_steps
    }), flush=True)

    while step_num < max_steps:
        action = agent.act(state)

        print(json.dumps({
            "type": "[STEP]",
            "step": step_num + 1,
            "action": action,
            "cost_before": state.get("previous_cost", 0)
        }), flush=True)

        if action == "NO_OP":
            break

        state, reward, done, info = env.step(action)
        final_reward = reward
        step_num += 1

        print(json.dumps({
            "type": "[STEP]",
            "step": step_num,
            "action": action,
            "reward": round(float(reward), 4),
            "cost_after": state.get("previous_cost", 0),
            "done": done
        }), flush=True)

        if done:
            break

    result = {
        "original_query": initial_sql,
        "optimized_query": state["sql"],
        "reward": final_reward,
        "final_cost_proxy": state["previous_cost"],
        "actions_taken": state["action_history"]
    }

    print(json.dumps({
        "type": "[END]",
        "original_query": initial_sql,
        "optimized_query": state["sql"],
        "reward": round(float(final_reward), 4),
        "final_cost_proxy": state["previous_cost"],
        "actions_taken": state["action_history"]
    }), flush=True)

    return result


# ── OpenEnv required endpoints ─────────────────────────────────────────────────

@app.post("/reset")
def reset(data: QueryInput = None):
    """Reset the environment. Returns initial observation."""
    query = data.query if data else "SELECT * FROM users WHERE age = 30"
    obs = _env.reset(query)
    return {"status": "ok", "observation": obs}


@app.get("/state")
def state():
    """Return current environment state (required by OpenEnv spec)."""
    return {"state": _env.get_state()}


@app.post("/step")
def step(data: ActionInput):
    """Take a step in the environment with the given action."""
    obs, reward, done, info = _env.step(data.action)
    return StepResult(
        observation=Observation(**obs),
        reward=float(reward),
        done=done,
        info=info
    )


@app.post("/infer")
def infer(data: QueryInput):
    """Run full baseline inference on a query."""
    result = run_inference(data.query)
    return {"output": result}


# ── Entrypoint for direct execution ───────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    # If a task file path or SQL string is passed as argument, run inference
    if len(sys.argv) > 1:
        task_arg = sys.argv[1]
        run_inference(task_arg)
    else:
        # Default: run on all 3 task files for baseline scoring
        task_files = ["easy.json", "medium.json", "hard.json"]
        for tf in task_files:
            if os.path.isfile(tf):
                print(f"\n=== Running task: {tf} ===", flush=True)
                result = run_inference(tf)
                print(f"Score: {result['reward']}", flush=True)
        uvicorn.run("inference:app", host="0.0.0.0", port=7860, reload=False)
