import { readFile } from "node:fs/promises";

import type {
  Incident,
  KnowledgeDocument,
  ServiceOwner,
  SupportTicket,
} from "./types.ts";

async function readFixture<T>(filename: string): Promise<T> {
  const url = new URL(`../../fixtures/${filename}`, import.meta.url);
  return JSON.parse(await readFile(url, "utf8")) as T;
}

export const loadTickets = () => readFixture<SupportTicket[]>("tickets.json");
export const loadKnowledge = () =>
  readFixture<KnowledgeDocument[]>("knowledge.json");
export const loadOwners = () => readFixture<ServiceOwner[]>("ownership.json");
export const loadIncidents = () => readFixture<Incident[]>("incidents.json");
