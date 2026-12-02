# .kiro directory

This directory contains the Kiro artifacts for IM2MCP.

## How IM2MCP was built with Kiro

IM2MCP was built entirely with **Kiro CLI**. The whole project — resolver,
MCP server, chat client, browser SDK, demo site, tests, documentation, and
the security hardening passes — was written through Kiro CLI sessions.
Development spanned multiple sessions and model selections within Kiro; the
Kiro client and workflow were constant, only the underlying model changed.

## Provenance of the files in this directory

At the time this directory was prepared for Kiroween 2026, **no project-level
`.kiro` artifacts existed** — no specs, steering documents, or hooks had been
created during development, and none are recoverable from earlier work. The
original development was conversational with Kiro (vibe-style iteration
through the CLI), not a formal spec-driven workflow.

Accordingly, everything in this directory is **newly authored for the
Kiroween submission**, based on the existing codebase and its documented
behavior. Nothing here claims to be an artifact created during the original
development of the application. No development history has been invented:

- The specs describe the system **as it exists today**, derived from reading
  the code and tests.
- The steering documents capture the project's real conventions and security
  constraints, derived from the source and from `SECURITY.md`.
- The hooks are practical automation for ongoing work in this repository.
  They were written for this submission, not recovered.

Kiro CLI is the Kiro client used for this entry.
