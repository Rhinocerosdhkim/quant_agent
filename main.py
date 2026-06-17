"""
미국 주식 퀀트 중장기 투자 플랜 생성 시스템
Multi-Agent Orchestrator — Claude Agent SDK

Architecture:
  Orchestrator (claude-opus-4-6)
    ├── 13f-analyst      → SEC 13F 기관투자자 분석 (WebSearch, WebFetch)
    ├── 13f-backtester   → 13F 전략 백테스팅 & 신호 신뢰도 검증 (WebSearch, WebFetch)
    ├── market-analyst   → 시장 분석 (WebSearch, WebFetch)
    ├── stock-screener   → 종목 스크리닝 (WebSearch, WebFetch)
    ├── portfolio-constructor → 포트폴리오 구성 (WebSearch, WebFetch)
    ├── risk-manager     → 리스크 관리 (WebSearch, WebFetch)
    └── report-writer    → 최종 리포트 작성

Usage:
    python main.py
    python main.py --capital 15000
    python main.py --capital 13000 --horizon 12
"""

import anyio
import argparse
import sys
from datetime import datetime
from pathlib import Path

from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    AssistantMessage,
    TextBlock,
    CLINotFoundError,
    CLIConnectionError,
)
from agents import get_all_agents


ORCHESTRATOR_SYSTEM = """You are a senior quantitative investment strategist.
Your role is to orchestrate 5 specialist agents to produce a comprehensive,
data-driven US stock market investment plan.

Always:
- Pass relevant context from earlier agents to later agents
- Use specific current data (2026) — not generic advice
- Produce actionable, numbered recommendations
- Maintain a professional, analytical tone"""


def build_orchestrator_prompt(capital: int, horizon_months: int) -> str:
    return f"""Create a comprehensive quantitative investment plan for ${capital:,} USD
in the US stock market with a {horizon_months}-month mid-to-long term horizon.

Today's date: {datetime.now().strftime("%Y-%m-%d")}

Execute the following pipeline IN ORDER. Each agent's output feeds into the next.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 1 — Institutional 13F Analysis
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `13f-analyst` agent with:
"Analyze the latest SEC 13F filings (Q4 2025 / early 2026) from the top 10 \
institutional investors and hedge funds. Identify consensus holdings, new positions, \
high-conviction adds, and sector rotation signals. This will inform a ${capital:,} \
mid-to-long term US equity portfolio."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 2 — 13F Strategy Backtesting
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `13f-backtester` agent with:
"Current 13F signals: [paste Step 1 results — consensus stocks, new entries, conviction adds]
Backtest the performance of similar 13F signals from Q1 2023 to Q4 2025 (8 quarters).
For each signal type (consensus holds, new entries, conviction adds), calculate:
hit rate vs S&P 500, average 6-month and 12-month returns, max drawdown, and Sharpe ratio.
Output a signal reliability table and recommend weighting for each signal type."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 3 — Market Analysis
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `market-analyst` agent with:
"13F institutional signals: [Step 1 key stocks and sectors]
13F backtest validation: [Step 2 signal reliability scores]
Analyze the current US stock market (as of {datetime.now().strftime("%B %Y")}) for a \
${capital:,} mid-to-long term investment. Identify market regime, top sectors, \
macro environment, and risk signals. Note which 13F signal types the backtest \
found most reliable in similar market regimes."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 4 — Stock Screening
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `stock-screener` agent with:
"13F current signals: [Step 1 — consensus, new entries, conviction adds]
13F backtest weights: [Step 2 — which signal types have highest alpha; historically \
reliable tickers]
Market analysis: [Step 3 results]
Screen US stocks for a ${capital:,} mid-to-long term portfolio (6-24 months).
Apply a COMPOSITE score: quant fundamentals + backtest-validated 13F signal weight.
Prioritize stocks where: (1) they appear in high-alpha 13F signal categories, \
AND (2) pass quant criteria. Penalize signal types the backtest found unreliable.
Provide 12 ranked candidates with composite scores (quant % + 13F signal %)."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 5 — Portfolio Construction
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `portfolio-constructor` agent with:
"Market context: [Step 3 summary]
Stock candidates with composite scores: [Step 4 top 10 stocks]
Backtest-validated strategy context: [Step 2 optimal holding periods and signal weights]
Construct an optimal ${capital:,} portfolio. Provide exact dollar allocations,
share counts at current prices, entry ranges, and 12-month price targets.
Align position sizing with backtest-recommended holding periods."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 6 — Risk Assessment
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `risk-manager` agent with:
"Portfolio allocation: [Step 5 complete portfolio]
Backtest max drawdown benchmarks: [Step 2 historical drawdown data per signal type]
Define stop-loss/take-profit levels for each position, calculate portfolio risk
metrics (beta, VaR, max drawdown), and run 4-scenario stress test.
Use the 13F backtest drawdown history as a reference for realistic worst-case estimates."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STEP 7 — Final Report
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Call the `report-writer` agent with:
"13F Institutional Analysis: [Step 1]
13F Backtest Validation: [Step 2]
Market Analysis: [Step 3]
Stock Selection (composite scores): [Step 4]
Portfolio Allocation: [Step 5]
Risk Framework: [Step 6]
Capital: ${capital:,} | Horizon: {horizon_months} months
Compile the complete quantitative investment plan report."

After Step 7, output ONLY the final report from the report-writer.
Do not add any commentary — just the report."""


async def run(capital: int, horizon_months: int, output_file: str | None) -> str:
    """메인 실행 함수 — 오케스트레이터 에이전트 실행"""

    print("=" * 60)
    print("  🇺🇸 US 주식 퀀트 중장기 투자 플랜 생성기")
    print("=" * 60)
    print(f"  💰 투자 자본   : ${capital:,}")
    print(f"  📅 투자 기간   : {horizon_months}개월")
    print(f"  🤖 AI 모델    : claude-opus-4-6")
    print("  📊 서브에이전트 : 7개 (13F 분석 + 백테스팅 포함)")
    print("=" * 60)
    print("\n에이전트 파이프라인 시작...\n")

    agents = get_all_agents()
    prompt = build_orchestrator_prompt(capital, horizon_months)

    final_plan: str | None = None
    session_id: str | None = None

    try:
        async for message in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                allowed_tools=["WebSearch", "WebFetch", "Agent"],
                model="claude-opus-4-6",
                system_prompt=ORCHESTRATOR_SYSTEM,
                max_turns=80,
                agents=agents,
                thinking={"type": "adaptive"},
            ),
        ):
            # 세션 초기화 — 세션 ID 캡처
            if isinstance(message, SystemMessage) and message.subtype == "init":
                session_id = message.data.get("session_id") if hasattr(message, "data") else None
                print(f"[세션 시작] ID: {session_id}\n")

            # 어시스턴트 메시지 — 진행 상황 스트리밍 출력
            elif isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock) and block.text.strip():
                        # 단계 진행 표시기
                        text = block.text
                        if any(
                            kw in text
                            for kw in [
                                "13f-analyst",
                                "13f-backtester",
                                "market-analyst",
                                "stock-screener",
                                "portfolio-constructor",
                                "risk-manager",
                                "report-writer",
                            ]
                        ):
                            print(f"⚙️  {text[:120]}...")
                        elif len(text) > 200:
                            # 중간 분석 결과 미리보기
                            print(f"\n[중간 결과 미리보기]\n{text[:300]}...\n")

            # 최종 결과
            elif isinstance(message, ResultMessage):
                final_plan = message.result
                print("\n✅ 퀀트 플랜 생성 완료!\n")

    except CLINotFoundError:
        print(
            "\n❌ Claude Code CLI를 찾을 수 없습니다.\n"
            "다음 명령어로 설치하세요:\n"
            "  pip install claude-agent-sdk\n"
            "  npm install -g @anthropic-ai/claude-code"
        )
        sys.exit(1)
    except CLIConnectionError as e:
        print(f"\n❌ 연결 오류: {e}")
        sys.exit(1)

    if not final_plan:
        print("⚠️  최종 플랜 생성에 실패했습니다.")
        sys.exit(1)

    # 출력
    print("=" * 60)
    print(final_plan)
    print("=" * 60)

    # 파일 저장
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        output_file = f"quant_plan_{capital}_{timestamp}.md"

    output_path = Path(output_file)
    output_path.write_text(
        f"<!-- Generated: {datetime.now().isoformat()} -->\n"
        f"<!-- Capital: ${capital:,} | Horizon: {horizon_months}mo -->\n\n"
        + final_plan,
        encoding="utf-8",
    )
    print(f"\n📄 플랜이 저장되었습니다: {output_path.resolve()}")

    return final_plan


def main():
    parser = argparse.ArgumentParser(
        description="미국 주식 퀀트 중장기 투자 플랜 생성기",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--capital",
        type=int,
        default=13_000,
        help="투자 자본 (USD)",
    )
    parser.add_argument(
        "--horizon",
        type=int,
        default=18,
        help="투자 기간 (개월)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="출력 파일명 (기본값: quant_plan_{capital}_{timestamp}.md)",
    )
    args = parser.parse_args()

    anyio.run(run, args.capital, args.horizon, args.output)


if __name__ == "__main__":
    main()
