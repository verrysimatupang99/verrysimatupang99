# Verry Bohal Immanuel Simatupang

**Software engineer with a design background.** I build agent infrastructure, MCP tooling, trading research platforms, and cloud operations systems.

![Location](https://img.shields.io/badge/location-Indonesia-0f172a?style=flat-square)
![Website](https://img.shields.io/badge/portfolio-verrysimatupang.dev-2563eb?style=flat-square)
![Org](https://img.shields.io/badge/lab-maximalabs.tech-16a34a?style=flat-square)
![Status](https://img.shields.io/badge/open_to-collaboration-f59e0b?style=flat-square)

🌐 [verrysimatupang.dev](https://verrysimatupang.dev) · [maximalabs.tech](https://maximalabs.tech) · [hello@maximalabs.tech](mailto:hello@maximalabs.tech)

I care about systems that are small enough to understand, local-first where possible, observable in production, and explicit about failure modes.

---

---

## Doing now

| Focus | Status |
| --- | --- |
| Wiring Centurion into agent tooling — the centurion-cli MCP wrapper and a workspace-inventory tool in Dev MCP Suite | Shipped 18–20 Dec 2026 |
| Maintaining Dev MCP Suite — security hardening across checkpoint, init, UI, and update-check; twelve releases on npm | Actively maintained |
| Pythia evidence gates — execution stays paper-first; promotion to live orders is gated on forward evidence | Paper-first · gated |
| Olympus in lockdown — the production shift-desk workspace keeps public details teaser-only | Lockdown · teaser-only |

## Selected public work

Most of my current public engineering work lives under [MaximaLabs](https://github.com/MaximaLabs).

### [Armada](https://github.com/MaximaLabs/armada)

Control plane for fleets of AI agents and servers.

- Append-only bus plus outbound-only node daemon; hosts poll outward, so there is no SSH fan-in and no inbound listener on managed hosts.
- Capability ladder (`allow`, `user`, `root`, `sandbox`) with host-side veto and deny-first policy enforcement.
- Zero runtime dependencies beyond the Python standard library; small single-file components designed to be read, audited, and operated.

### [Dev MCP Suite](https://github.com/MaximaLabs/dev-mcp-suite)

Local-first Model Context Protocol tooling for coding agents.

- Four core MCP servers cover persistent project memory, session handoff/resume, file checkpoints, and token-efficient context briefings.
- An optional Armada fleet-ops server exposes controlled host health and job workflows to MCP clients.
- Quickstart: `npx -y @maximalabs/dev-mcp-suite init`

---

---

## Recently shipped

Merged pull requests across the public repos, newest first — each row links to its PR.

| Date | Repo | Change |
| --- | --- | --- |
| 2026-12-20 | dev-mcp-suite | [centurion_workspaces MCP tool](https://github.com/MaximaLabs/dev-mcp-suite/pull/24) |
| 2026-12-20 | maximalabs-web | [sitemap.xml for canonical public routes](https://github.com/MaximaLabs/maximalabs-web/pull/25) |
| 2026-12-19 | dev-mcp-suite | [centurion-cli MCP wrapper scaffold](https://github.com/MaximaLabs/dev-mcp-suite/pull/23) |
| 2026-12-19 | armada | [hygiene workflow for the fleet bus CI](https://github.com/MaximaLabs/armada/pull/17) |
| 2026-12-19 | verry-portfolio | [Centurion card added to selected work](https://github.com/verrysimatupang99/verry-portfolio/pull/3) |
| 2026-12-18 | dev-mcp-suite | [missing v3.5 tool contract implemented](https://github.com/MaximaLabs/dev-mcp-suite/pull/22) |

## Focus areas

| Area | What I build |
| --- | --- |
| Agent infrastructure | Coordination primitives, memory/handoff systems, controlled execution, and audit trails for coding and operations agents. |
| MCP tooling | Local-first servers that make agent context durable, inspectable, and portable across MCP clients. |
| Trading research | Research pipelines, telemetry, journals, and execution-quality measurement for multi-market trading experiments. |
| Cloud operations | Kubernetes and cloud guardrails, cost and credential scanning, incident workflows, deployment automation, and operational runbooks. |
| Design | Brand systems, UI direction, and visual communication for technical products. |

---

## Operating principles

1. Local-first where feasible; zero telemetry by default.
2. Small components that can be read, tested, and rolled back.
3. Automation must be policy-gated, auditable, and least-privilege.
4. Evidence over claims: tests, logs, diffs, and reproducible commands.

---

## Toolbox

**Languages:** Python, TypeScript/JavaScript, Go, SQL  
**Infrastructure:** Linux, Docker, Kubernetes, PostgreSQL, AWS, GCP, Alibaba Cloud  
**Product/design:** Node.js, React/Next.js, Svelte, Figma, brand systems

---

## Contribution activity

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/verrysimatupang99/verrysimatupang99/output/github-contribution-grid-snake-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/verrysimatupang99/verrysimatupang99/output/github-contribution-grid-snake.svg">
    <img alt="GitHub contribution grid snake animation" src="https://raw.githubusercontent.com/verrysimatupang99/verrysimatupang99/output/github-contribution-grid-snake.svg">
  </picture>
</div>

---

## Support

If the open-source work is useful, you can support it through [Saweria](https://saweria.co/sijuling).
