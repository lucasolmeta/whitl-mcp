# Whitl (`whitl-mcp`)

Whitl is an upcoming intelligent, local-first developer proxy implemented as a Model Context Protocol (MCP) server. Named after the process of shaving down extraneous material, Whitl sits quietly between your favorite AI-native IDEs (like Cursor, VS Code, or Claude Code) and your LLM endpoints. It automatically optimizes context size, enforces strict privacy boundaries, and intelligently routes traffic to maximize efficiency and security.

---

## The Vision

Modern AI development workflows suffer from massive context bloat, runaway API costs, and serious security risks regarding proprietary code and PII leakage. Whitl fixes this at the protocol layer. 

By operating locally as a background MCP process over standard input/output (stdio), Whitl intercepts outbound LLM payloads to prune dead weight, strip sensitive data, and leverage local open-weights infrastructure before hitting costly cloud models.

---

## Planned Core Capabilities

### 1. Token & Context Optimization
*   **Structural Pruning:** Shaves down verbose framework code, repetitive syntax, and unnecessary boilerplate without sacrificing semantic intent.
*   **YAGNI Code Instruction:** Enforces tight, minimal code generation paradigms by compressing prompts before they hit the wire.

### 2. Privacy & PII Sanitizer
*   **Local Scrubbing:** Automatically detects and replaces names, proprietary API keys, credentials, and configuration data locally.
*   **Zero-Leak Cloud Failover:** Ensures that only fully sanitized payloads are ever transmitted to external cloud providers.

### 3. Intelligent Local-First Routing
*   **Tiered Execution:** Runs basic tasks, structural refactors, and simple queries locally using optimized local models like DeepSeek or Qwen.
*   **Smart Escalation:** Automatically escalates to heavy reasoning cloud models only when the task complexity genuinely requires it.

### 4. Persistent Conversational Memory
*   **Embedded Context Cache:** Utilizes a lightweight, local vector database (such as LanceDB) to maintain user context across multiple programming sessions without inflating token counts.

---

Whitl is built entirely on the open standard **Model Context Protocol (MCP)**. This architecture ensures complete platform neutrality:
*   **Write Once, Deploy Everywhere:** Runs natively across any editor or tool that supports the MCP standard.
*   **Zero UI Bloat:** No new text editor to install, no complex UI extensions, and no disruption to your current engineering workflow.
*   **Process Isolation:** Operates as a decoupled background service, guaranteeing that prompt manipulation tasks never degrade editor performance.