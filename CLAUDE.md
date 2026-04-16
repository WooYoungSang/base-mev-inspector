---
id: CLAUDE-MEV-Inspector
note_type: harness
title: "CLAUDE.md — Base MEV Inspector"
agent_platform: claude-code
status: active
---

# CLAUDE.md — Base MEV Inspector

> **Micro-Bet 기반. Phase 전환마다 구조화된 리포트 필수.**
> Grant 제출 기한: 2026-04-17

## Project Context

- **Project ID**: `grant-base-mev-inspector`
- **Size / Appetite**: Small (4-8h)
- **Tech Stack**: Python (FastAPI), TypeScript (Next.js 14), PostgreSQL + TimescaleDB
- **Language**: Python + TypeScript

---

## Build / Test / Lint

```bash
# Build
cd backend && pip install -r requirements.txt && cd ../frontend && npm run build

# Test
cd backend && pytest && cd ../frontend && npm test

# Lint
cd backend && ruff check . && cd ../frontend && eslint .
```

## No-Touch Files
`node_modules/`, `.env`

## No-Gos
- MEV 추출/실행
- 프론트러닝/백러닝

## Acceptance Criteria
- [ ] 샌드위치 감지율 > 90%
- [ ] 블록 분석 < 5초
- [ ] 작동하는 대시보드 + API 엔드포인트

## Kill Condition
Base L2 블록 데이터 접근 불가

---

## Micro-Bet Execution Rules

### Phase 기반 실행
```
[Shape] → [Build] → [Ship] → [Reflect]
```
- **Appetite**: Small (4-8h) — 연장 없음
- **50% 시점**: Hill Position 확인 → Position ≤ 4 경보
- **75% 시점**: Ship-or-Cut 강제 판단

### SSOT 우선순위
1. Pitch → 2. Bet → 3. UoW → 4. ADR/FR/NFR → 5. 기존 패턴 → 6. 테스트 → 7. 구현 세부

### Spec → Contract → Test → Code 순서 (필수)
1. spec 확인/갱신
2. contract 확인/갱신
3. failing test 추가/수정
4. smallest safe code diff
5. targeted → broader verification

## Scope
- **S1-Data**: Block scanner, Sandwich/Frontrun/Backrun/Arbitrage Detector, Profit Calculator
- **S2-API**: FastAPI 5 endpoints
- **S3-UI**: Next.js 14 dashboard

## Report Format

```markdown
📋 [PHASE] REPORT — Base MEV Inspector
Phase: [Shape|Build|Ship|Reflect]
Scope: [S1-Data | S2-API | S3-UI | ALL]
---
### Done
### Blockers
### Next
### Grant Readiness
- [ ] GitHub repo (WooYoungSang/base-mev-inspector)
- [ ] 라이브 URL
```
