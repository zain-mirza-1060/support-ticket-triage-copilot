# Product Support Copilot

**Timebox: 60 minutes**

## Context

Talkiatry's Tier 1 support teams submit product questions and issues through Jira. A product-support expert currently reviews each request, searches internal documentation and prior knowledge, responds when possible, and escalates to product or engineering teams when needed.

This works, but it depends heavily on one person's time and institutional knowledge. We want to explore where AI could make the workflow faster and more consistent without reducing trust or removing appropriate human judgment.

## Assignment

Build a working prototype of a **Product Support Copilot**.

Given an incoming support ticket, the copilot should use the available information to help the support expert decide how to handle it and provide a useful response or next step. Some requests may be answerable from existing information; others may require more information or human involvement.

You decide what behavior is most important for a credible first version and how the system should demonstrate it.

## Starter repository

The repository provides:

- A small set of synthetic support tickets and internal documents
- Mock interfaces for knowledge search, service ownership, active incidents, and a language model
- Equivalent Python and TypeScript starters
- A placeholder implementation and basic environment tests

Everything runs locally. No external credentials are required.

## During the session

- Ask the questions you would normally ask when taking on this problem.
- Choose either Python or TypeScript.
- Implement a thin, working end-to-end approach.
- Demonstrate its behavior on the supplied examples.
- Add the tests or evaluations you consider most valuable within the time available.
- Be prepared to explain your assumptions, priorities, tradeoffs, and next steps toward production.

We do not expect every possible case to be handled or every supplied tool to be used.

## Out of scope

You do not need to build a user interface, production deployment, or real Jira, Notion, or model-provider integration. You may change the supplied types or interfaces if that supports your approach.

> The problem intentionally leaves some product and technical decisions unspecified. Clarifying the problem and choosing what not to build are part of the exercise.

## Choose a language

Use either starter. They expose equivalent fixtures, tools, and placeholder behavior.

### Python 3.11+

```bash
cd python
python3 -m unittest discover -s tests
python3 -m support_copilot.demo
```

Start with [`python/support_copilot/copilot.py`](python/support_copilot/copilot.py).

### TypeScript on Node.js 22.18+

```bash
cd typescript
npm test
npm run demo
```

Start with [`typescript/src/supportCopilot.ts`](typescript/src/supportCopilot.ts).

No package installation or external credentials are required for either option.
