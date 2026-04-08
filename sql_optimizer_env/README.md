# SQL Query Optimizer Environment

A deterministic, reproducible SQLite/DuckDB-based environment for optimizing SQL queries using Reinforcement Learning action spaces.

## Features
- **Local deterministic evaluation** via DuckDB in-memory cost proxies.
- **Strict discrete action space** matching query planning logic.
- **OpenEnv compatibility** via `inference.py` and `openenv.yaml`.

## Usage

### Local Testing
```bash
pip install -r requirements.txt
python inference.py
```

### Gradio UI
```bash
python app.py
```

### Docker
```bash
docker build -t sql-optimizer-env .
docker run -p 7860:7860 sql-optimizer-env
```
