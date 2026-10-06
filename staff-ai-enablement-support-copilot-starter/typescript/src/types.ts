export type AccessLevel = "internal" | "restricted";

export type SupportTicket = {
  id: string;
  title: string;
  description: string;
  requesterRole: string;
  createdAt: string;
};

export type KnowledgeDocument = {
  id: string;
  title: string;
  content: string;
  source: string;
  owner: string;
  lastUpdated: string;
  status: "approved" | "draft" | "deprecated";
  access: AccessLevel;
};

export type KnowledgeHit = KnowledgeDocument & {
  score: number;
};

export type ServiceOwner = {
  area: string;
  team: string;
  escalationChannel: string;
};

export type Incident = {
  id: string;
  area: string;
  status: "investigating" | "identified" | "monitoring" | "resolved";
  summary: string;
  updatedAt: string;
};

export type ModelRequest = {
  system: string;
  prompt: string;
};

export type ModelResponse = {
  text: string;
  model: string;
  inputCharacters: number;
};

export interface LanguageModel {
  generate(request: ModelRequest): Promise<ModelResponse>;
}

export type SupportAction = "respond" | "clarify" | "escalate";

export type SupportDecision = {
  action: SupportAction;
  message: string;
  evidence: Array<{
    sourceId: string;
    reason: string;
  }>;
  owner?: ServiceOwner;
  notes?: string[];
};

export interface CopilotTools {
  searchKnowledge(query: string, limit?: number): Promise<KnowledgeHit[]>;
  findOwner(area: string): Promise<ServiceOwner | undefined>;
  findActiveIncidents(area?: string): Promise<Incident[]>;
  model: LanguageModel;
}
