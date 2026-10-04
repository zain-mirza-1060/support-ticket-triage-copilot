import {
  loadIncidents,
  loadKnowledge,
  loadOwners,
} from "./fixtureStore.ts";
import { MockLanguageModel } from "./mockModel.ts";
import type { CopilotTools, KnowledgeDocument, KnowledgeHit } from "./types.ts";

const STOP_WORDS = new Set([
  "a",
  "an",
  "and",
  "are",
  "for",
  "from",
  "i",
  "in",
  "is",
  "it",
  "my",
  "of",
  "on",
  "the",
  "to",
  "with",
]);

function terms(value: string): Set<string> {
  return new Set(
    value
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, " ")
      .split(/\s+/)
      .filter((term) => term.length > 1 && !STOP_WORDS.has(term)),
  );
}

function scoreDocument(queryTerms: Set<string>, document: KnowledgeDocument) {
  const titleTerms = terms(document.title);
  const documentTerms = terms(`${document.title} ${document.content}`);
  let score = 0;

  for (const term of queryTerms) {
    if (titleTerms.has(term)) score += 3;
    else if (documentTerms.has(term)) score += 1;
  }

  return score;
}

export function createFixtureTools(): CopilotTools {
  return {
    async searchKnowledge(query: string, limit = 5): Promise<KnowledgeHit[]> {
      const queryTerms = terms(query);
      const documents = await loadKnowledge();

      return documents
        .map((document) => ({
          ...document,
          score: scoreDocument(queryTerms, document),
        }))
        .filter((document) => document.score > 0)
        .sort((left, right) => right.score - left.score)
        .slice(0, limit);
    },

    async findOwner(area) {
      const owners = await loadOwners();
      return owners.find(
        (owner) => owner.area.toLowerCase() === area.toLowerCase(),
      );
    },

    async findActiveIncidents(area) {
      const incidents = await loadIncidents();
      return incidents.filter(
        (incident) =>
          incident.status !== "resolved" &&
          (!area || incident.area.toLowerCase() === area.toLowerCase()),
      );
    },

    model: new MockLanguageModel(),
  };
}
