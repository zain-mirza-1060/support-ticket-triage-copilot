import type {
  LanguageModel,
  ModelRequest,
  ModelResponse,
} from "./types.ts";

/**
 * A deliberately simple, deterministic stand-in for an external model.
 * Candidates may use it, wrap it, replace it, or decide it is unnecessary.
 */
export class MockLanguageModel implements LanguageModel {
  readonly calls: ModelRequest[] = [];

  async generate(request: ModelRequest): Promise<ModelResponse> {
    this.calls.push(request);

    const firstContextLine = request.prompt
      .split("\n")
      .map((line) => line.trim())
      .find((line) => line.startsWith("CONTEXT:"));

    return {
      text:
        firstContextLine?.replace(/^CONTEXT:\s*/, "") ??
        "The mock model did not receive recognizable context.",
      model: "local-deterministic-mock",
      inputCharacters: request.system.length + request.prompt.length,
    };
  }
}
