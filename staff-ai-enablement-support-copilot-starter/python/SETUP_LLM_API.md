# Setting Up LLM API Keys

This guide explains how to configure API keys for production LLM usage.

## Quick Start

### Step 1: Get an API Key

**Option A: Anthropic Claude (Recommended)**
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key
5. Copy the key (starts with `sk-ant-api03-`)

**Option B: OpenAI GPT-4 (Alternative)**
1. Go to https://platform.openai.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key
5. Copy the key (starts with `sk-`)

### Step 2: Set Environment Variable

**Option A: Create `.env` file (Recommended for local development)**

```bash
cd /Users/dev/Desktop/staff-ai-enablement-support-copilot-starter/python

# Copy the example file
cp .env.example .env

# Edit .env and add your key
nano .env  # or use your preferred editor
```

Add to `.env`:
```bash
ANTHROPIC_API_KEY=sk-ant-api03-your-actual-key-here
```

**Option B: Set in shell (Temporary - just for current session)**

```bash
# For Anthropic Claude
export ANTHROPIC_API_KEY="sk-ant-api03-your-actual-key-here"

# OR for OpenAI
export OPENAI_API_KEY="sk-your-actual-key-here"
```

**Option C: Add to shell profile (Permanent - all sessions)**

```bash
# For bash
echo 'export ANTHROPIC_API_KEY="sk-ant-api03-your-actual-key-here"' >> ~/.bashrc
source ~/.bashrc

# For zsh (macOS default)
echo 'export ANTHROPIC_API_KEY="sk-ant-api03-your-actual-key-here"' >> ~/.zshrc
source ~/.zshrc
```

### Step 3: Install Required Package

```bash
# For Anthropic Claude
pip install anthropic

# OR for OpenAI
pip install openai
```

### Step 4: Update `tools.py` to Use Real LLM

**Edit**: `support_copilot/tools.py`

**Find this section** (around line 80):
```python
def create_fixture_tools() -> CopilotTools:
    """Create tools using fixture data (for testing)."""
    return CopilotTools(
        search_knowledge=search_fixture_knowledge,
        find_owner=find_fixture_owner,
        find_active_incidents=find_fixture_active_incidents,
        model=MockLanguageModel(),  # ← Using mock
    )
```

**Add this new function**:
```python
def create_production_tools() -> CopilotTools:
    """Create tools with real LLM (for production)."""
    from .claude_model import ClaudeModel

    return CopilotTools(
        search_knowledge=search_fixture_knowledge,
        find_owner=find_fixture_owner,
        find_active_incidents=find_fixture_active_incidents,
        model=ClaudeModel(),  # ← Using real Claude API
    )
```

### Step 5: Update Your Code to Use Production Tools

**For demo script** (`demo.py`):
```python
# Change this:
from support_copilot.tools import create_fixture_tools

# To this:
from support_copilot.tools import create_production_tools

# And use:
tools = create_production_tools()  # Instead of create_fixture_tools()
```

**For copilot** (`copilot.py`):
```python
async def handle_support_ticket(
    ticket: SupportTicket,
    tools: CopilotTools  # Passed in from caller
) -> SupportDecision:
    # ... rest of code stays the same
```

**When calling**:
```python
from support_copilot.copilot import handle_support_ticket
from support_copilot.tools import create_production_tools

tools = create_production_tools()
result = await handle_support_ticket(ticket, tools)
```

---

## Environment Variable Priority

The API key is loaded in this order (first found wins):

1. **Passed directly** to constructor:
   ```python
   model = ClaudeModel(api_key="sk-ant-...")
   ```

2. **Environment variable**:
   ```bash
   export ANTHROPIC_API_KEY="sk-ant-..."
   ```

3. **`.env` file** (if using python-dotenv):
   ```bash
   ANTHROPIC_API_KEY=sk-ant-...
   ```

---

## Using `.env` Files (Recommended)

### Install python-dotenv

```bash
pip install python-dotenv
```

### Load in your code

**Add to top of `demo.py` or entry point**:
```python
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Now ANTHROPIC_API_KEY is available via os.getenv()
```

### `.env` file structure

```bash
# .env (NEVER commit this file!)
ANTHROPIC_API_KEY=sk-ant-api03-your-actual-key-here
ENVIRONMENT=production
LOG_LEVEL=INFO
```

### Security: Add to `.gitignore`

```bash
# Add this to .gitignore
.env
.env.local
.env.*.local
```

---

## Choosing Between Claude and OpenAI

| Feature | Claude 3.5 Sonnet | GPT-4 Turbo |
|---------|-------------------|-------------|
| **Context Window** | 200K tokens | 128K tokens |
| **Speed** | Fast | Fast |
| **Cost (Input)** | $3/M tokens | $10/M tokens |
| **Cost (Output)** | $15/M tokens | $30/M tokens |
| **Best For** | Long context, analysis | General purpose |
| **Our Use Case** | ✅ Excellent | ✅ Good |

**Recommendation**: Use **Claude 3.5 Sonnet** for:
- Better cost (3x cheaper)
- Longer context (200K tokens)
- Great reasoning for support decisions

---

## Testing Your Setup

### Test 1: Check API Key is Set

```bash
# For bash/zsh
echo $ANTHROPIC_API_KEY

# Should show your key (or part of it)
# If empty, key is not set
```

### Test 2: Quick Python Test

```python
import os
print("API Key set:", bool(os.getenv("ANTHROPIC_API_KEY")))
```

### Test 3: Test Claude Model Directly

```python
import asyncio
from support_copilot.claude_model import ClaudeModel

async def test():
    model = ClaudeModel()
    response = await model.generate(
        system="You are a helpful assistant.",
        prompt="Say 'API working!' if you can read this."
    )
    print(response.text)

asyncio.run(test())
```

**Expected output**: "API working!" (or similar)

### Test 4: Run Demo with Real LLM

```bash
# Update demo.py to use create_production_tools()
python demo.py
```

---

## Production Deployment

### AWS Secrets Manager

```python
import boto3
import json

def get_api_key_from_aws():
    """Get API key from AWS Secrets Manager."""
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId='support-copilot/anthropic-api-key')
    secret = json.loads(response['SecretString'])
    return secret['ANTHROPIC_API_KEY']

# Use in production
from support_copilot.claude_model import ClaudeModel
model = ClaudeModel(api_key=get_api_key_from_aws())
```

### Docker

**Dockerfile**:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt

# API key passed at runtime via environment
ENV ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}

CMD ["python", "-m", "support_copilot.demo"]
```

**Run**:
```bash
docker run -e ANTHROPIC_API_KEY="sk-ant-..." your-image
```

### Kubernetes Secret

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: llm-api-keys
type: Opaque
stringData:
  ANTHROPIC_API_KEY: sk-ant-api03-your-key-here
```

**Use in Pod**:
```yaml
env:
  - name: ANTHROPIC_API_KEY
    valueFrom:
      secretKeyRef:
        name: llm-api-keys
        key: ANTHROPIC_API_KEY
```

---

## Cost Estimation

### Example Support Copilot Usage

**Per Ticket**:
- Input: ~2,000 tokens (ticket + knowledge + context)
- Output: ~100 tokens (decision + reasoning)

**Claude 3.5 Sonnet Pricing**:
- Input: $3 per 1M tokens = $0.003 per 1K tokens
- Output: $15 per 1M tokens = $0.015 per 1K tokens

**Cost per Ticket**:
- Input: 2K tokens × $0.003 = $0.006
- Output: 0.1K tokens × $0.015 = $0.0015
- **Total: ~$0.0075 per ticket**

**At Scale**:
- 100 tickets/day: **$0.75/day** = $22.50/month
- 1,000 tickets/day: **$7.50/day** = $225/month
- 10,000 tickets/day: **$75/day** = $2,250/month

### Using Hybrid Engine (Recommended)

If 70% of tickets trigger safety rules (no LLM call):
- 1,000 tickets/day × 30% = 300 LLM calls
- 300 × $0.0075 = **$2.25/day** = $67.50/month

**Savings: 70% reduction in LLM costs**

---

## Troubleshooting

### Error: "No API key provided"

**Solution**: Make sure environment variable is set
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Error: "anthropic package not installed"

**Solution**: Install the package
```bash
pip install anthropic
```

### Error: "Authentication error"

**Solution**: Check your API key is valid
- Log in to https://console.anthropic.com/
- Verify key is active
- Regenerate if needed

### Error: "Rate limit exceeded"

**Solution**: Add retry logic or upgrade plan
```python
import time
from anthropic import RateLimitError

try:
    response = await model.generate(system, prompt)
except RateLimitError:
    time.sleep(60)  # Wait 1 minute
    response = await model.generate(system, prompt)
```

### API calls are slow

**Expected**: 500ms - 2s per call
**If slower**: Check network, region, or try different model

---

## Next Steps

1. ✅ Get API key from Anthropic or OpenAI
2. ✅ Set environment variable (`.env` file recommended)
3. ✅ Install required package (`pip install anthropic`)
4. ✅ Update `tools.py` to add `create_production_tools()`
5. ✅ Test with `demo.py`
6. ✅ Update `copilot.py` imports to use LLM decision engine
7. ✅ Deploy to production with proper secret management

Your LLM-powered support copilot is ready! 🚀
