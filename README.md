# Quant Agent

A multi-agent system that automatically generates **mid-to-long-term quantitative
investment plans** for the US stock market. Built on the
[Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python), a single
orchestrator coordinates seven specialist sub-agents in a sequential pipeline.

## Architecture

```
Orchestrator (claude-opus)
  ├── 13f-analyst           → Institutional 13F filing analysis (SEC)
  ├── 13f-backtester        → Backtests 13F signals & validates reliability
  ├── market-analyst        → Market regime, macro & sector analysis
  ├── stock-screener        → Screening via composite quant + 13F score
  ├── portfolio-constructor → Capital allocation, entry ranges, price targets
  ├── risk-manager          → Stop-loss/take-profit, VaR, stress testing
  └── report-writer         → Final investment report
```

Each agent's output feeds into the next, so institutional signals (13F holdings) are
first validated by backtesting, then carried through portfolio construction and risk
management.

## Installation

```bash
pip install -r requirements.txt
npm install -g @anthropic-ai/claude-code   # Claude Code CLI required
```

## Usage

```bash
python main.py                              # defaults: $13,000 / 18 months
python main.py --capital 15000              # set capital
python main.py --capital 13000 --horizon 12 # set capital + horizon
python main.py --output my_plan.md          # set output filename
```

When the run finishes, the final plan is printed to the console and saved as a
Markdown file.

## Options

| Option | Default | Description |
|--------|---------|-------------|
| `--capital` | `13000` | Investment capital (USD) |
| `--horizon` | `18` | Investment horizon (months) |
| `--output` | auto-generated | Output filename |

## Tech Stack

- **Claude Agent SDK** — multi-agent orchestration
- **WebSearch / WebFetch** — real-time market & institutional data
- **Python (anyio)** — asynchronous agent execution

> ⚠️ This project is for learning and experimentation only and is not investment
> advice. Make your own investment decisions.
