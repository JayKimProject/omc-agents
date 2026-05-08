# omc-agents

A Python implementation of the **OneManCompany (OMC)** multi-agent framework from the paper:

> *"From Skills to Talent: Organising Heterogeneous Agents as a Real-World Company"*  
> Yu et al., arXiv:2604.22446, Apr 2026

---

## What's implemented

### Core framework (`omc/`)

| Component | File | Description |
|---|---|---|
| **Task FSM** | `models.py` | 7-state lifecycle: `pending → processing → completed → accepted → finished` |
| **TaskTree** | `models.py` | AND-tree with DAG dependency edges; bottom-up completion propagation |
| **Talent** | `models.py` | Portable agent identity: system prompt, tools, working principles |
| **Employee** | `models.py` | Talent + container (Anthropic API); tracks performance history |
| **Organisation** | `org.py` | Manages workforce and per-employee tool registries |
| **Agent loop** | `agent.py` | Standard Anthropic tool-use loop (runs until `end_turn`) |
| **E²R Orchestrator** | `e2r.py` | Explore → Execute → Review loop with DAG scheduling |

### Agents (`agents/`)

- **Founding team**: COO, HR, EA — bootstrapped in every instance
- **Talent Market**: Researcher, Writer — recruited on demand for the demo

### Tools (`tools/`)

- `search_github_repos` — GitHub Search REST API
- `read_file` / `write_file` — Storage interface (OMC Container)

---

## Demo: GitHub AI Agent Weekly Trends

Recreates **Case Study 1** from the paper.

**Flow:**
```
CEO prompt
  └─ COO decomposes → 2 subtasks
       ├─ [Researcher] search_github_repos ×N → output/research_data.md
       └─ [Writer]     read research → write output/trend_report.md
  └─ COO reviews & accepts
```

### Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env — set ANTHROPIC_API_KEY (and optionally GITHUB_TOKEN)
```

### Run

```bash
python demo.py
```

Output files appear in `output/`:
- `research_data.md` — raw GitHub repo data collected by the Researcher
- `trend_report.md` — polished weekly trend article produced by the Writer

---

## Architecture

```
Organisation
├── COO  (Chief Operating Officer)   ← decomposes + reviews
├── HR   (Human Resources Manager)   ← lifecycle management
├── EA   (Executive Assistant)        ← coordination
├── Researcher  ←─── Talent Market   ← tool: search_github_repos
└── Writer      ←─── Talent Market   ← tool: read_file / write_file
```

The **E²R loop** (Explore-Execute-Review) mirrors MCTS structure:
1. **Explore** — COO calls Claude to produce a JSON task decomposition
2. **Execute** — each leaf task runs its assigned employee's agent loop
3. **Review** — COO accepts/rejects; status propagates bottom-up via AND-semantics

---

## Extending

**Add a new agent to the Talent Market:**
```python
from omc.models import Talent

MY_TALENT = Talent(
    name="MyAgent",
    role="...",
    system_prompt="...",
    working_principles=["..."],
    tools=[{...}],  # Anthropic tool_use schema
)
```

**Register and hire:**
```python
org.hire(MY_TALENT, tools={"my_tool": my_tool_fn})
```

**Add more demo tasks** by changing `CEO_PROMPT` in `demo.py`.

---

## Paper reference

```bibtex
@article{yu2026omc,
  title   = {From Skills to Talent: Organising Heterogeneous Agents as a Real-World Company},
  author  = {Yu, Zhengxu and Fu, Yu and He, Zhiyuan and Huang, Yuxuan and
             Yiu, Lee Ka and Fang, Meng and Luo, Weilin and Wang, Jun},
  journal = {arXiv preprint arXiv:2604.22446},
  year    = {2026}
}
```
