# Known tools — researched September 2026

Facts below were gathered on 2026-09-28/29. "Code read" means the source was inspected;
otherwise the finding comes from the README, issues and independent articles. The
verdict is a default for a solo creator/developer — re-judge fit against profile.md, and
re-check anything that may have changed (versions, CVEs, stars) if older than 60 days.

## Rejected by default (❌)

| Tool | What it is | Why not |
|---|---|---|
| OmniRoute (diegosouzapw/OmniRoute) | Local AI gateway/proxy, 350+ providers, "1.6B free tokens/month", auto-fallback | CVE-2026-88062: unauthenticated remote code execution, CVSS 9.5 (≤3.8.49). Connecting a Claude subscription breaks Anthropic policy; the maintainer's own issue #4118 reports Team/Max accounts banned within ~1 minute. "Free" tokens come from third-party free tiers that see all prompts and code; fallback goes to cheaper models, not stronger ones |
| Headroom (headroomlabs-ai/headroom) | Compression proxy in front of the API | Anonymous telemetry beacon on by default; every request passes through it; subscription use unclear; drops the 1M context unless configured; overlaps context-mode |
| claude-mem (thedotmack/claude-mem) | Session memory plugin that AI-summarises every tool call | Consumes usage to summarise (free hosted period, then your plan or API keys); installs Bun, uv, Chroma and a background worker; optional cloud sync; overlaps built-in memory |
| Caveman (JuliusBrussee/caveman) | "Talk like a caveman" output compression | Cuts output tokens only (~65%) and adds ~1–1.5k input tokens every turn; degrades non-English replies |
| Everything Claude Code / ECC (affaan-m) | Bundle: 28 agents, 119 skills, 60 commands, hooks, "instincts" | Floods the skill listing; formatter/TDD hooks run on every edit; self-learning writes are undocumented. Cherry-pick single pieces only, vetted separately |
| Ruflo, formerly Claude Flow (ruvnet/ruflo) | Multi-agent swarm platform | Swarms multiply token use; savings/benchmark claims unverified; 1,400+ releases; heavy MCP/hooks; Claude Code has native subagents/teams; cloud runtime bills the API |
| save_tokens / token-saver skills | Handover files; delegate to free models via OpenCode | Duplicates memory; free models are weaker |
| image-to-code / screenshot-to-code skills | Screenshot → UI code | Claude already does this with vision; many unknown small forks |
| Ian Xiaohei Illustrations (helloianneo) | Hand-drawn 16:9 article illustrations with a mascot | Built for Codex's image_gen (Claude Code has no native image generation); annotations in Chinese; the mascot is the author's IP |

## Later / conditional (⏸)

| Tool | What it is | Condition / caveat |
|---|---|---|
| Claude Code Router (musistudio) | Proxy that sends Claude Code requests to other providers | Works with API keys only, not your subscription; "fallback" triggers on provider errors, not when Claude credits run out; other models run weaker inside Claude Code. Fine as a pay-per-use backup via OpenRouter |
| Agent Reach (Panniantong) | Installer for ~10 scraper CLIs (X, Reddit, YouTube, Instagram…) | X/Instagram/Facebook/LinkedIn run on your login cookies — only with a separate throwaway account, never your main one. Zero-config parts (yt-dlp, feedparser, gh) usable directly. Jina Reader sends URLs to a third party |
| Obscura (headless Rust browser) + obscura-skill | Lightweight Chrome replacement for scraping | Main selling point is anti-bot "stealth" (fingerprint spoofing) — don't use that part; unsigned native binary; many forks, unclear original. Prefer Playwright CLI unless RAM is the bottleneck |
| Graphify | Builds a knowledge graph of a codebase/docs | Worth it on large codebases; doc/image pass spends tokens up front; many forks |
| SupoClip (FujiwaraChoki) | Open-source OpusClip: long video → viral short clips | Needs Docker and an AssemblyAI key; for long-form content (podcasts, streams) |
| LLM council with GPT/Gemini (e.g. gcpdev/llm-council-skill) | Cross-vendor second opinions | Needs paid API keys |
| n8n-skills + n8n-mcp (czlonkowski) | Build n8n workflows | Only if you use n8n |

## Trial (🧪)

| Tool | What it is | Watch for |
|---|---|---|
| task-observer (rebelytics/one-skill-to-rule-them-all) | Watches sessions, proposes new skills/improvements; never edits on its own | Token overhead every substantial session; has helper scripts to read |
| Prompt Master (nidhinjs/prompt-master) | Writes tool-specific prompts for 20+ AI tools | ~500 lines loaded per use; up to 3 clarifying questions; English-oriented; many forks |
| Superpowers (obra/superpowers) | Structured planning, subagents, TDD, debugging | Heavy; slows small tasks — scope to app/system projects |
| HyperFrames (heygen-com/hyperframes) | HTML/CSS → MP4 via Chrome + ffmpeg, Apache 2.0 | No documented RTL/Arabic support; Node 22+ |
| marketingskills (coreyhaines31) | Copywriting, CRO, SEO, email | English-market framing |

## Recommended (✅)

| Tool | What it is | Notes |
|---|---|---|
| context-mode (mksglu/context-mode) — code read | Keeps big command output out of the context; restores state after compaction | ELv2. Only outbound calls: npm version check + an opt-in paid platform bridge. On slow connections first boot can hang on background `npm install better-sqlite3` — install deps by hand, repeat after upgrades. Adds a SessionStart cache-heal hook to settings.json |
| CodeBurn (getagentseal/codeburn) | Local report of where tokens went, by project/task/tool | Reads local session files only; pricing table from LiteLLM; install a pinned version rather than `npx` latest |
| Ponytail (DietrichGebert/ponytail) | "Laziest senior dev": least code that solves the task + over-engineering review | Overlaps Karpathy guidelines — pick one; scope to code work |
| taste-skill (Leonxlnx/taste-skill) | Anti-generic frontend design judgement | Overlaps Anthropic's frontend-design — pick one |
| web-design-guidelines (vercel-labs/agent-skills) | Audits UI code against 100+ rules | Fetches rules from vercel.com on every run |
| Playwright CLI (microsoft/playwright-cli) | Official, token-efficient browser automation | Downloads Chromium |
| claude-code-setup (anthropics/claude-plugins-official) | Recommends hooks/skills/MCP for a codebase | Official, read-only |
| last30days (mvanhorn/last30days-skill) | Researches a topic across Reddit/X/YouTube/HN from the last 30 days | Token-heavy; results are signals, not proof — make it manual-only |
| Claude Council (amgadelgamal/claude-council) | 4 Claude subagents answer, peer-review anonymously, synthesise | ~100–200k tokens per question; manual-only, big decisions; small project (vet the code) |
| DESIGN.md collections (VoltAgent/awesome-design-md) | Brand design-system files to guide UI generation | Reference only; inspiration, don't clone a brand |

## Key sources

- OmniRoute CVE-2026-88062: https://www.ionix.io/threat-center/cve-2026-88062/
- OmniRoute ban report by its maintainer: https://github.com/diegosouzapw/OmniRoute/issues/4118
- Anthropic subscription-auth policy: https://alternativeto.net/news/2026/2/anthropic-officially-bans-using-subscription-authentication-for-third-party-claude-use
- Router ban-risk comparison: https://cuihuan.github.io/awesome-ai-gateway/compare/coding-agent-routers-2026.html
- Headroom telemetry default: https://github.com/headroomlabs-ai/headroom
- Caveman savings caveat: https://andrew.ooo/posts/caveman-claude-code-skill-token-savings-review/
- Claude Code Router providers/fallback: https://github.com/musistudio/claude-code-router
- Agent Reach access methods: https://github.com/Panniantong/Agent-Reach/blob/main/docs/README_en.md
- NVIDIA SkillSpector (31,132 skills: 26.1% vulnerable, 5.2% likely malicious): https://github.com/nvidia/skillspector

## Vetting tools

| Tool | Notes |
|---|---|
| NVIDIA SkillSpector | Static scanner for skills. On a large, legitimate plugin it returned CRITICAL / "DO NOT INSTALL" from ~600 false positives. Useful as a pointer on small skills; never as the sole verdict |
