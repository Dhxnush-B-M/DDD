import os
import requests
import json
import re

class AIAgent:
    def __init__(self):
        self.api_base_url = os.getenv("API_BASE_URL", "http://localhost:8000")
        self.model_name = os.getenv("MODEL_NAME", "sql-optimizer-env")
        self.hf_token = os.getenv("HF_TOKEN")
        self.headers = {"Content-Type": "application/json"}
        if self.hf_token:
            self.headers["Authorization"] = f"Bearer {self.hf_token}"

    def act(self, state):
        sql = state.get("sql", "")
        indexes = state.get("indexes", [])
        schema = state.get("schema", {})
        
        prompt = f"""You are a strict DB query optimizing reinforcement learning agent.

Current SQL: {sql}
Schema: {json.dumps(schema)}
Active Indexes: {indexes}
Action History: {state.get("action_history", [])}

Choose exactly one action from:
- ADD_INDEX(table.column)
- REMOVE_INDEX(table.column)
- REWRITE_JOIN_ORDER
- PUSH_FILTER_DOWN
- SIMPLIFY_SUBQUERY
- NO_OP

Output ONLY the action string with no additional text or formatting."""

        # Attempt to call an OpenAI compatible /v1/chat/completions endpoint (e.g. HuggingFace TGI, vLLM, local openenv mocker)
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.01,
            "max_tokens": 50
        }

        try:
            endpoint = f"{self.api_base_url.rstrip('/')}"
            # Standardize checking for typical endpoint suffixes
            if not endpoint.endswith("/v1/chat/completions") and not endpoint.endswith("/generate"):
                endpoint += "/v1/chat/completions"
                
            response = requests.post(endpoint, headers=self.headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                result_json = response.json()
                
                # Parse OpenAI compliant structure
                if "choices" in result_json:
                    answer = result_json["choices"][0]["message"]["content"].strip()
                # Parse simple HuggingFace inference text generation pipeline
                elif isinstance(result_json, list) and "generated_text" in result_json[0]:
                    text = result_json[0]["generated_text"]
                    answer = text.replace(prompt, "").strip()
                else:
                    return "NO_OP"

                # Extract exact action using strict regex to ensure bounds
                match = re.search(r"(ADD_INDEX\([a-zA-Z0-9_\.]+\)|REMOVE_INDEX\([a-zA-Z0-9_\.]+\)|REWRITE_JOIN_ORDER|PUSH_FILTER_DOWN|SIMPLIFY_SUBQUERY|NO_OP)", answer)
                if match:
                    return match.group(1)
        except Exception as e:
            # Environment bounds strict handling
            print(f"Agent Prediction Warning: LLM invocation failed ({e}). Returning NO_OP")
            
        return "NO_OP"
