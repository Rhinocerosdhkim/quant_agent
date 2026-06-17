# Quant Agent

미국 주식 **퀀트 중장기 투자 플랜**을 자동 생성하는 멀티 에이전트 시스템입니다.
[Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) 기반으로,
하나의 오케스트레이터가 7개의 전문 서브에이전트를 순차 파이프라인으로 조율합니다.

## 아키텍처

```
Orchestrator (claude-opus)
  ├── 13f-analyst          → SEC 13F 기관투자자 분석
  ├── 13f-backtester       → 13F 전략 백테스팅 & 신호 신뢰도 검증
  ├── market-analyst       → 시장 레짐 · 매크로 · 섹터 분석
  ├── stock-screener       → 퀀트 + 13F 복합 점수 기반 종목 스크리닝
  ├── portfolio-constructor → 자본 배분 · 진입가 · 목표가 산출
  ├── risk-manager         → 손절/익절 · VaR · 스트레스 테스트
  └── report-writer        → 최종 투자 리포트 작성
```

각 에이전트의 출력이 다음 단계의 입력으로 전달되어, 기관투자자 신호(13F)를
백테스트로 검증한 뒤 포트폴리오 구성과 리스크 관리까지 이어지는 흐름입니다.

## 설치

```bash
pip install -r requirements.txt
npm install -g @anthropic-ai/claude-code   # Claude Code CLI 필요
```

## 사용법

```bash
python main.py                              # 기본값: $13,000 / 18개월
python main.py --capital 15000              # 자본 지정
python main.py --capital 13000 --horizon 12 # 자본 + 기간 지정
python main.py --output my_plan.md          # 출력 파일명 지정
```

실행이 끝나면 최종 플랜이 콘솔에 출력되고 마크다운 파일로 저장됩니다.

## 옵션

| 옵션 | 기본값 | 설명 |
|------|--------|------|
| `--capital` | `13000` | 투자 자본 (USD) |
| `--horizon` | `18` | 투자 기간 (개월) |
| `--output` | 자동 생성 | 출력 파일명 |

## 기술 스택

- **Claude Agent SDK** — 멀티 에이전트 오케스트레이션
- **WebSearch / WebFetch** — 실시간 시장·기관 데이터 수집
- **Python (anyio)** — 비동기 에이전트 실행

> ⚠️ 본 프로젝트는 학습·실험 목적이며 투자 자문이 아닙니다. 투자 결정은 본인의 판단으로 하세요.
