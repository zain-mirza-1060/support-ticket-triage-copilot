# ContextAggregator Component

## Overview

The `ContextAggregator` component gathers context from multiple tools in parallel to provide comprehensive information for support ticket analysis. It combines knowledge documents, active incidents, and service owner information into a single aggregated context.

## Files

- **`context_aggregator.py`** - Main implementation
- **`../tests/test_context_aggregator.py`** - Comprehensive unit tests
- **`../demo_context_aggregator.py`** - Demonstration script

## Components

### AggregatedContext (Dataclass)

Contains the combined results from all tools:

```python
@dataclass
class AggregatedContext:
    knowledge_docs: list[KnowledgeDocument]
    active_incidents: list[Incident]
    service_owner: ServiceOwner | None
```

### ContextAggregator (Class)

Main aggregator class with the following methods:

#### `search_knowledge(ticket: SupportTicket, tools: CopilotTools) -> list[KnowledgeDocument]`

Searches the knowledge base using ticket information:
- Combines ticket title and description into a search query
- Calls `tools.search_knowledge(query, limit=5)`
- Returns up to 5 relevant knowledge documents with scores

#### `find_incidents(area: str | None, tools: CopilotTools) -> list[Incident]`

Finds active incidents for the specified area:
- Calls `tools.find_active_incidents(area)` if area is provided
- Calls `tools.find_active_incidents()` for all areas if area is None
- Filters out resolved incidents (status != "resolved")
- Returns only active incidents

#### `find_owner(area: str | None, tools: CopilotTools) -> ServiceOwner | None`

Finds the service owner for the specified area:
- Returns None if area is None
- Calls `tools.find_owner(area)` if area is provided
- Returns ServiceOwner or None

#### `aggregate(ticket: SupportTicket, area: str | None, tools: CopilotTools) -> AggregatedContext`

Main method that aggregates all context in parallel:
- Uses `asyncio.gather()` to execute all three methods concurrently
- Returns `AggregatedContext` with all gathered data

## Key Features

1. **Parallel Execution**: Uses `asyncio.gather()` to fetch all data simultaneously for optimal performance
2. **Incident Filtering**: Automatically filters out resolved incidents
3. **Area Handling**: Gracefully handles both specific areas and None (all areas)
4. **Simple Pass-through**: Direct pass-through of tool results with minimal processing

## Usage Example

```python
import asyncio
from support_copilot.context_aggregator import ContextAggregator
from support_copilot.tools import create_fixture_tools
from support_copilot.fixture_store import load_tickets

async def main():
    aggregator = ContextAggregator()
    tools = create_fixture_tools()
    tickets = load_tickets()

    # Aggregate with specific area
    context = await aggregator.aggregate(tickets[0], "patient-portal", tools)

    print(f"Found {len(context.knowledge_docs)} knowledge documents")
    print(f"Found {len(context.active_incidents)} active incidents")
    if context.service_owner:
        print(f"Owner: {context.service_owner.team}")

asyncio.run(main())
```

## Testing

Run the tests with:

```bash
pytest tests/test_context_aggregator.py -v
```

Run the demonstration:

```bash
python demo_context_aggregator.py
```

## Test Coverage

The test suite includes:

1. **Aggregate method tests**:
   - Verifies all three methods are called
   - Tests with and without area specification
   - Verifies parallel execution using `asyncio.gather()`

2. **Incident filtering tests**:
   - Ensures resolved incidents are filtered out
   - Tests with specific area and all areas

3. **Individual method tests**:
   - `search_knowledge()` - verifies query construction
   - `find_incidents()` - verifies filtering and area handling
   - `find_owner()` - verifies area handling and None cases

4. **Integration tests**:
   - Tests with real fixture data
   - Verifies end-to-end functionality

## Implementation Notes

- All methods are async to support parallel execution
- The component handles None areas gracefully throughout
- Incident filtering is done after fetching from tools (simple list comprehension)
- No complex logic - focuses on orchestration and filtering
- Uses type hints from `types.py` for strong typing
