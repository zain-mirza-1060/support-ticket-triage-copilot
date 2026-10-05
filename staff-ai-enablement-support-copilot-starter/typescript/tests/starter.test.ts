import assert from "node:assert/strict";
import test from "node:test";

import { loadTickets } from "../src/fixtureStore.ts";
import { createFixtureTools } from "../src/tools.ts";

test("starter fixtures can be loaded", async () => {
  const tickets = await loadTickets();
  assert.ok(tickets.length >= 3);
  assert.ok(tickets.every((ticket) => ticket.id && ticket.description));
});

test("knowledge search and operational tools are available", async () => {
  const tools = createFixtureTools();
  const hits = await tools.searchKnowledge("expired portal invitation");
  const incidents = await tools.findActiveIncidents("scheduling");
  const owner = await tools.findOwner("patient-portal");

  assert.ok(hits.some((hit) => hit.id === "KB-103"));
  assert.equal(incidents[0]?.id, "INC-2041");
  assert.equal(owner?.team, "Portal Platform");
});
