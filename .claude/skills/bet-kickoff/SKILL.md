---
name: bet-kickoff
description: "Base MEV Inspector Bet 시작 시 Preflight + Shape 자동화"
allowed-tools: Read, Grep, Glob, Bash
---

## Process
1. 코드베이스 구조 스캔 (Python + TypeScript)
2. build baseline: `cd backend && pip install -r requirements.txt && cd ../frontend && npm run build`
3. no_touch 확인: `node_modules/`, `.env`
4. Scope 분해 (S1-Data, S2-API, S3-UI)
5. 📋 PREFLIGHT REPORT + SHAPE REPORT 생성

## Output
- Preflight Report (연결 상태, Baseline)
- Shape Report (Scope 분해, 구현 계획)
