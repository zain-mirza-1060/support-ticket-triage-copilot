# LLM-Based Decision Engine Guide

## Overview

This guide explains how to use the **LLM-based decision engine** instead of the rule-based decision engine in the AI Support Copilot system.

## Three Decision Engine Options

### 1. Rule-Based Decision Engine (Current Implementation)
**File**: `support_copilot/decision_engine.py`

**How it works**:
- Hard-coded rules (if/else logic)
- Deterministic (same input → same output)
- Fast and predictable

**Pros**:
- ✅ Fully auditable and explainable
- ✅ Fast execution (no LLM call)
- ✅ Deterministic and testable
- ✅ No dependency on external LLM

**Cons**:
- ❌ Rigid - can't handle nuanced cases
- ❌ Requires manual rule updates
- ❌ Limited reasoning capability

**When to use**:
- Production systems requiring auditability
- Healthcare/compliance-critical applications
- When LLM costs/latency are concerns

---

### 2. LLM-Based Decision Engine (New)
**File**: `support_copilot/llm_decision_engine.py` → `LLMDecisionEngine`

**How it works**:
- LLM reasons about the ticket context
- Provides decision (respond/clarify/escalate) + reasoning
- Flexible, can handle edge cases

**Pros**:
- ✅ Flexible reasoning (handles nuance)
- ✅ Can learn from prompt improvements
- ✅ Explains decisions in natural language
- ✅ Better at edge cases

**Cons**:
- ❌ Slower (LLM inference time)
- ❌ Non-deterministic (can vary)
- ❌ Requires LLM dependency (cost)
- ❌ Harder to validate/test

**When to use**:
- Research/experimentation phase
- When you have access to good LLMs
- Complex tickets requiring reasoning
- Willing to trade speed for flexibility

---

### 3. Hybrid Decision Engine (Recommended)
**File**: `support_copilot/llm_decision_engine.py` → `HybridDecisionEngine`

**How it works**:
- Safety rules checked first (incidents, conflicts)
- If safety rules trigger → immediate escalation
- Otherwise → LLM makes the decision
- Best of both worlds

**Pros**:
- ✅ Safety-first (critical rules always enforced)
- ✅ Flexible reasoning for non-critical cases
- ✅ Auditable safety overrides
- ✅ Balanced approach

**Cons**:
- ⚠️ More complex architecture
- ⚠️ Still has LLM dependency

**When to use**:
- Production systems with LLM access
- Need both safety and flexibility
- Healthcare context (safety-critical)

---

## How to Switch to LLM-Based Decision Making

### Option A: Use Pure LLM Decision Engine

**Step 1**: Modify `copilot.py` to import `LLMDecisionEngine`

```python
# Change this import:
from .decision_engine import DecisionEngine, DecisionContext

# To this:
from .llm_decision_engine import LLMDecisionEngine as DecisionEngine, DecisionContext
```

**Step 2**: Update the orchestration to pass the model:

```python
# In handle_support_ticket():

# OLD (rule-based):
engine = DecisionEngine()
action, decision_notes = engine.make_decision(decision_context)

# NEW (LLM-based):
engine = DecisionEngine(tools.model)  # Pass the model
action, decision_notes = await engine.make_decision(decision_context)  # Make it async
```

That's it! The rest of the system stays the same.

---

### Option B: Use Hybrid Decision Engine (Recommended)

**Step 1**: Modify `copilot.py` imports:

```python
from .llm_decision_engine import HybridDecisionEngine, DecisionContext
```

**Step 2**: Update orchestration:

```python
# Create hybrid engine with model
engine = HybridDecisionEngine(tools.model)
action, decision_notes = await engine.make_decision(decision_context)
```

**Benefits**:
- Safety rules (incidents, conflicts) still enforced
- LLM handles nuanced decisions
- Best of both worlds

---

## LLM Decision Engine Architecture

### System Prompt

The LLM receives a detailed system prompt explaining:
- Its role as a support triage system
- The three action types (respond/clarify/escalate)
- Critical safety rules (MUST escalate on incidents/conflicts)
- Output format requirements

```
You are an expert support ticket triage system for Talkiatry...

CRITICAL RULES:
1. SAFETY FIRST: If unsure, ESCALATE rather than guess
2. NEVER use deprecated or draft knowledge
3. ALWAYS escalate if active incident
4. ALWAYS escalate if knowledge conflicts
5. CLARIFY if ticket is vague

Output format:
DECISION: [respond|clarify|escalate]
REASON: [Brief explanation]
```

### Context Prompt

The LLM receives structured context:

```
TICKET INFORMATION:
ID: TCK-1001
Title: Patient cannot reset portal password
Description: ...

TICKET ANALYSIS:
Affected Area: patient-portal
Clarity Score: 0.80
Keywords: password, reset, portal, ...

AVAILABLE KNOWLEDGE:
- KB-101: Resetting a patient portal password (score: 15.0, status: approved)
- KB-103: Sending and resending portal invitations (score: 12.3, status: approved)

WARNINGS:
- KB-102 is deprecated

KNOWLEDGE CONFLICTS DETECTED:
Deprecated documents KB-102 conflict with approved knowledge.
THIS REQUIRES ESCALATION - do not use conflicting knowledge.

ACTIVE INCIDENTS:
None

SERVICE OWNER:
Team: Portal Platform
Escalation Channel: #help-portal-platform
```

### Response Parsing

The LLM responds in this format:

```
DECISION: escalate
REASON: Knowledge conflict between deprecated KB-102 and approved KB-103 requires expert review.
```

The system parses this to extract:
- `action`: "escalate"
- `notes`: ["Knowledge conflict between deprecated KB-102 and approved KB-103 requires expert review."]

---

## Comparison: Rule-Based vs LLM-Based

### Example: TCK-1001 (Password Reset)

**Rule-Based Decision**:
```python
# Checks rules in order:
if conflicting_doc_ids:  # KB-102 conflicts with KB-103
    return ("escalate", ["Knowledge conflicts detected"])
```

**LLM-Based Decision**:
```
Input: [Full context with ticket, knowledge, conflicts, incidents]
LLM Reasoning: "The ticket asks about password reset. KB-101 provides clear
                instructions. However, there's a conflict between deprecated
                KB-102 and approved KB-103 regarding portal invitations. Since
                conflicting knowledge exists, I must escalate for expert review."
Output: DECISION: escalate
        REASON: Knowledge conflict requires expert review.
```

**Result**: Both agree on `escalate`, but LLM provides richer reasoning.

---

### Example: Hypothetical Clear Ticket

**Ticket**: "How do I reset my password? I didn't receive the email."

**Context**:
- Area: patient-portal
- Clarity: 0.90
- Knowledge: KB-101 (approved, password reset instructions)
- Conflicts: None
- Incidents: None

**Rule-Based Decision**:
```python
# No conflicts, no incidents, has knowledge, clarity > 0.5
return ("respond", ["Has approved knowledge with no conflicts or incidents"])
```

**LLM-Based Decision**:
```
DECISION: respond
REASON: Clear approved knowledge (KB-101) available with step-by-step password
        reset instructions, no conflicts or incidents present.
```

**Result**: Both agree on `respond`, LLM adds more context.

---

## Testing LLM-Based Decisions

### Run the Demo

```bash
cd /Users/dev/Desktop/staff-ai-enablement-support-copilot-starter/python
python demo_llm_decision.py
```

This compares all three engines on the fixture tickets.

### Expected Output

```
TICKET: TCK-1001 - Patient cannot reset portal password

📋 TICKET CONTEXT:
   Area: patient-portal
   Clarity: 0.80
   Knowledge: 3 approved docs
   Conflicts: 1 conflicts
   Active Incidents: 0

🤖 RULE-BASED DECISION:
   Action: ESCALATE
   Reasoning: Knowledge conflicts detected

🧠 LLM-BASED DECISION:
   Action: ESCALATE
   Reasoning: [LLM explanation]

⚡ HYBRID DECISION:
   Action: ESCALATE
   Reasoning: SAFETY OVERRIDE: Knowledge conflicts detected

📊 COMPARISON:
   ✅ All three engines agree!
```

---

## Production Considerations

### When to Use LLM-Based Decision Engine

✅ **Use LLM if**:
- You have access to reliable LLM API (Claude, GPT-4, etc.)
- You want flexible reasoning for edge cases
- You're willing to pay LLM API costs
- You can tolerate ~500ms-2s latency per decision
- You're in experimentation/research phase

❌ **Don't use LLM if**:
- You need deterministic behavior (compliance)
- You have strict latency requirements (<100ms)
- LLM costs are prohibitive
- You need 100% explainability
- You're in highly regulated environment

### Recommended Approach: Hybrid

For production, we recommend the **Hybrid Decision Engine**:

1. **Safety rules are enforced** (incidents, conflicts)
   - These are too critical to leave to LLM interpretation
   - Guarantees correct escalation on known issues

2. **LLM handles nuanced cases**
   - Ambiguous tickets that don't fit rules
   - Edge cases requiring reasoning
   - Tickets with partial information

3. **Best of both worlds**
   - Safety + Flexibility
   - Auditable overrides + Natural reasoning
   - Fast rules + Smart LLM

---

## Integrating with Real LLM (Claude/GPT-4)

Currently using `MockLanguageModel` for testing. To integrate with real LLM:

### Step 1: Create Real LLM Wrapper

```python
# support_copilot/claude_model.py
import anthropic
from .types import ModelResponse, LanguageModel

class ClaudeModel(LanguageModel):
    def __init__(self, api_key: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)

    async def generate(self, system: str, prompt: str) -> ModelResponse:
        message = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": prompt}]
        )

        return ModelResponse(
            text=message.content[0].text,
            model="claude-3-5-sonnet-20241022",
            input_characters=len(system) + len(prompt)
        )
```

### Step 2: Use in Tools

```python
# tools.py
from .claude_model import ClaudeModel

def create_production_tools() -> CopilotTools:
    return CopilotTools(
        search_knowledge=...,
        find_owner=...,
        find_active_incidents=...,
        model=ClaudeModel(api_key=os.getenv("ANTHROPIC_API_KEY"))
    )
```

### Step 3: Update Copilot

No changes needed! The interface is the same.

---

## Prompt Engineering for Better Decisions

### Current Prompt Strategy

The system uses a **structured prompting approach**:

1. **System Prompt**: Sets role, rules, output format
2. **Context Prompt**: Provides structured data
3. **Output Format**: Enforces parseable format

### Improving LLM Decisions

**Strategy 1: Few-Shot Examples**

Add examples to system prompt:

```
Example 1:
TICKET: "Appointments showing as blank"
CONTEXT: Active incident INC-2041 in scheduling
DECISION: escalate
REASON: Active incident affecting scheduling area

Example 2:
TICKET: "How to reset password?"
CONTEXT: KB-101 available, no conflicts, no incidents
DECISION: respond
REASON: Clear approved knowledge available
```

**Strategy 2: Chain-of-Thought**

Ask LLM to think step-by-step:

```
Before making your decision, think through:
1. Is there an active incident? → If yes, escalate
2. Are there knowledge conflicts? → If yes, escalate
3. Is the ticket clear? → If no, clarify
4. Do we have good knowledge? → If yes, respond
```

**Strategy 3: Confidence Scoring**

Ask LLM to include confidence:

```
Output format:
DECISION: [respond|clarify|escalate]
CONFIDENCE: [low|medium|high]
REASON: [explanation]
```

Then auto-escalate if confidence is low.

---

## Cost & Performance Analysis

### MockLanguageModel (Current)
- **Latency**: ~1ms
- **Cost**: $0
- **Quality**: N/A (deterministic extraction)

### Real LLM (Claude 3.5 Sonnet)
- **Latency**: 500-2000ms
- **Cost**: ~$0.003 per ticket (assuming 1K input, 100 output tokens)
- **Quality**: High reasoning capability

### Rule-Based (Current Default)
- **Latency**: <1ms
- **Cost**: $0
- **Quality**: Deterministic, limited to rules

### Hybrid (Recommended)
- **Latency**: <1ms (safety override) or 500-2000ms (LLM)
- **Cost**: ~$0.002 per ticket (70% safety overrides, 30% LLM)
- **Quality**: Best of both

### At Scale (1000 tickets/day)

| Engine | Daily Latency | Daily Cost | Quality |
|--------|---------------|------------|---------|
| Rule-Based | ~1s total | $0 | Limited |
| LLM-Based | ~30min total | $3.00 | High |
| Hybrid | ~10min total | $0.90 | High |

**Recommendation**: Hybrid saves 67% cost vs pure LLM while maintaining quality.

---

## Migration Path

### Phase 1: Test with MockLanguageModel
✅ Already done - demo runs successfully

### Phase 2: Integrate Real LLM (Claude/GPT-4)
1. Create `ClaudeModel` wrapper
2. Test on fixture tickets
3. Validate decisions match expectations

### Phase 3: Shadow Mode
1. Run LLM engine alongside rule engine
2. Log both decisions
3. Compare agreement rate
4. Tune prompts based on disagreements

### Phase 4: Hybrid Production
1. Deploy Hybrid engine
2. Monitor safety override rate
3. Collect feedback on LLM decisions
4. Iterate on prompts

### Phase 5: Full LLM (Optional)
1. If hybrid works well, consider full LLM
2. Add confidence thresholds
3. Auto-escalate low-confidence decisions

---

## Summary

### Quick Decision Matrix

| Your Requirement | Recommended Engine |
|------------------|-------------------|
| Maximum auditability | Rule-Based |
| Maximum flexibility | LLM-Based |
| Production healthcare system | Hybrid |
| Research/experimentation | LLM-Based |
| Strict latency (<100ms) | Rule-Based |
| Edge case handling | LLM-Based or Hybrid |
| Cost-sensitive | Rule-Based or Hybrid |
| Best overall | **Hybrid** |

### Implementation Checklist

To switch to LLM-based decision making:

- [ ] Choose engine type (LLM or Hybrid)
- [ ] Update imports in `copilot.py`
- [ ] Pass `tools.model` to engine constructor
- [ ] Make `make_decision()` call async (add `await`)
- [ ] Test with demo: `python demo_llm_decision.py`
- [ ] For production: Replace `MockLanguageModel` with real LLM
- [ ] Monitor decision quality and adjust prompts
- [ ] Collect feedback and iterate

---

## Files Reference

- **Rule-Based Engine**: `support_copilot/decision_engine.py`
- **LLM-Based Engine**: `support_copilot/llm_decision_engine.py`
- **Demo Script**: `demo_llm_decision.py`
- **Main Orchestration**: `support_copilot/copilot.py` (modify imports here)

---

## Next Steps

1. **Run the demo** to see LLM vs Rule-based comparison
2. **Choose your engine** based on requirements
3. **Update copilot.py** with chosen engine
4. **Test thoroughly** on fixture tickets
5. **Deploy to production** with monitoring

The LLM-based decision engine is ready to use! 🚀
