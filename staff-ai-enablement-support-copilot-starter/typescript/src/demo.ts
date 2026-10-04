import { loadTickets } from "./fixtureStore.ts";
import { handleSupportTicket } from "./supportCopilot.ts";
import { createFixtureTools } from "./tools.ts";

const requestedTicketId = process.argv[2];
const tickets = await loadTickets();
const selectedTickets = requestedTicketId
  ? tickets.filter((ticket) => ticket.id === requestedTicketId)
  : tickets;

if (selectedTickets.length === 0) {
  console.error(`No fixture ticket found for ${requestedTicketId}.`);
  process.exitCode = 1;
} else {
  for (const ticket of selectedTickets) {
    const result = await handleSupportTicket(ticket, createFixtureTools());
    console.log(`\n${ticket.id}: ${ticket.title}`);
    console.log(JSON.stringify(result, null, 2));
  }
}
