import gradio as gr
from env import SQLOptimizerEnv
from baseline import BaselineAgent
from ai_agent import AIAgent
import json
import os
import warnings
warnings.filterwarnings('ignore')

# Global history for demo purposes
query_history = []

def optimize_query(query, agent_type):
    env = SQLOptimizerEnv()
    
    # Select Agent
    if agent_type == "AI-Driven (LLM)":
        agent = AIAgent()
    else:
        agent = BaselineAgent()
    
    state = env.reset(query)
    
    done = False
    max_steps = 3
    step = 0
    final_reward = 0.0
    
    while step < max_steps:
        action = agent.act(state)
        if action == "NO_OP":
            break
            
        state, reward, done, _ = env.step(action)
        final_reward = reward
        step += 1
        
        if done:
            break
            
    cost_before = int(env.initial_cost)
    cost_after = int(state["previous_cost"])
    reward_score = round(float(final_reward), 2)
    optimized_sql = state["sql"]
    
    # Save to global history
    history_entry = {
        "original": query,
        "agent": agent_type,
        "reward": reward_score,
        "improvement": f"{cost_before} → {cost_after}"
    }
    query_history.insert(0, history_entry)
    if len(query_history) > 6:
        query_history.pop()
        
    return optimized_sql, reward_score, cost_before, cost_after, render_history()

def render_history():
    """Generates HTML for a grid layout of history cards."""
    if not query_history:
        return "<div style='text-align:center; padding:20px; color:#666;'>No optimization history yet.</div>"
    
    html = "<div style='display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 15px; padding: 10px;'>"
    for item in query_history:
        agent_color = "#007bff" if "AI" in item['agent'] else "#6c757d"
        html += f"""
        <div style='background: white; border: 1px solid #e0e0e0; border-top: 4px solid {agent_color}; border-radius: 8px; padding: 15px; box-shadow: 0 4px 6px rgba(0,0,0,0.05);'>
            <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;'>
                <span style='font-size: 0.75em; font-weight: bold; color: {agent_color}; text-transform: uppercase;'>{item['agent']}</span>
                <span style='font-size: 0.85em; background: #e8f5e9; color: #2e7d32; padding: 2px 8px; border-radius: 12px; font-weight: bold;'>{item['reward']} Score</span>
            </div>
            <code style='display: block; background: #f5f5f5; padding: 10px; border-radius: 4px; font-size: 0.85em; overflow-x: auto; margin-bottom: 12px;'>{item['original']}</code>
            <div style='font-size: 0.8em; color: #666; text-align: right;'>Cost: {item['improvement']}</div>
        </div>
        """
    html += "</div>"
    return html

with gr.Blocks(theme=gr.themes.Default(), title="SQL Optimizer Agent") as demo:
    gr.HTML("<div style='text-align: center; padding: 20px;'><h1>🧠 SQL Query Optimizer RL Environment</h1><p>Optimize your slow SQL with specialized agents.</p></div>")
    
    with gr.Row():
        with gr.Column(scale=2):
            input_query = gr.Textbox(lines=5, label="Enter Slow SQL Query", placeholder="SELECT * FROM users JOIN orders...", value="SELECT * FROM users WHERE age = 30")
            agent_choice = gr.Radio(["Rule-Based (Baseline)", "AI-Driven (LLM)"], label="Select Optimization Agent", value="Rule-Based (Baseline)")
            btn = gr.Button("🚀 Execute Optimization", variant="primary")
        
        with gr.Column(scale=1):
            out_sql = gr.Textbox(label="Optimized Result", interactive=False)
            with gr.Row():
                out_reward = gr.Number(label="Final Reward")
                out_cost_before = gr.Number(label="Initial Cost")
                out_cost_after = gr.Number(label="Final Cost")
    
    gr.Markdown("---")
    gr.Markdown("### 🕒 Recent Collective History (Grid View)")
    history_display = gr.HTML(value=render_history())
    
    btn.click(
        fn=optimize_query,
        inputs=[input_query, agent_choice],
        outputs=[out_sql, out_reward, out_cost_before, out_cost_after, history_display]
    )

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
