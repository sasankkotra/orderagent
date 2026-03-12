# 🚀 Quick Start Guide

Get the Restaurant Order Agent running in 5 minutes!

## Prerequisites

- Python 3.9+
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

## Installation (2 minutes)

### Option 1: Automated Setup (macOS/Linux)

```bash
chmod +x setup.sh
./setup.sh
```

The script will:
- ✅ Check Python version
- ✅ Create virtual environment
- ✅ Install dependencies
- ✅ Create `.env` file

### Option 2: Manual Setup

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env
```

## Configuration (1 minute)

Edit `.env` and add your OpenAI API key:

```bash
# Open in your favorite editor
nano .env
# OR
code .env
```

Update this line:
```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

Optional: Choose your model (default: gpt-3.5-turbo)
```env
OPENAI_MODEL=gpt-4  # For better results (higher cost)
```

## Run the Agent (30 seconds)

### Option A: Interactive CLI

```bash
python main.py
```

You'll see:
```
╔═══════════════════════════════════════════════════════════╗
║          🍽️  AI RESTAURANT ORDER AGENT  🍽️              ║
╚═══════════════════════════════════════════════════════════╝

1. 👤 Start New Session (Existing Customer)
2. ➕ Create New Customer
3. 📋 View All Customers
4. 🍽️  View Restaurant Menu
5. 📊 View Statistics
6. 🚪 Exit
```

### Option B: API Server

```bash
python api.py
```

Then visit:
- **API Docs**: http://localhost:8000/docs
- **API**: http://localhost:8000

### Option C: Run Examples

```bash
python examples.py
```

This runs 5 demo scenarios showing different features.

## First Conversation (1 minute)

1. **Create a customer:**
   - Choose option `2` from main menu
   - Enter customer details
   - Add any allergens (e.g., "dairy, nuts")

2. **Start a session:**
   - Choose option `1`
   - Select your customer
   - Start chatting!

3. **Example conversation:**
   ```
   You: Hi! What appetizers do you have?
   
   Agent: Welcome back, Alice! I remember you have allergies to 
          dairy and nuts. Here are safe appetizers for you:
          
          1. ✅ Bruschetta - $8.99
             (dairy-free, nut-free)
          2. ✅ Spring Rolls - $7.99
             (vegan, dairy-free, nut-free)
   
   You: I'll take the Spring Rolls!
   
   Agent: Great choice! The Spring Rolls are safe for your 
          allergies. Would you like to order anything else?
   
   You: No, just that please.
   
   Agent: Perfect! Let me confirm your order:
          • Spring Rolls - $7.99
          
          Shall I place this order?
   
   You: Yes!
   
   Agent: ✅ Order confirmed! Your Spring Rolls will be ready 
          in about 12 minutes. Thank you! 🍽️
   ```

## Quick API Test

Start the server:
```bash
python api.py
```

Test with curl:

```bash
# Create customer
curl -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "test_001",
    "name": "Test User",
    "allergens": ["dairy"]
  }'

# Start session
curl -X POST http://localhost:8000/sessions/start \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "test_001"}'

# Copy the session_id from response, then chat
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session_test_001_...",
    "message": "What can I order?"
  }'
```

Or use the **interactive API docs** at http://localhost:8000/docs

## Troubleshooting

### ❌ Error: "OPENAI_API_KEY not found"

**Solution:** Make sure you've:
1. Created `.env` file
2. Added your API key
3. No spaces around the `=` sign

### ❌ Error: "No module named 'langchain'"

**Solution:** 
```bash
source venv/bin/activate  # Activate venv first!
pip install -r requirements.txt
```

### ❌ Error: "Rate limit exceeded"

**Solution:** You've hit OpenAI's rate limit. Wait a minute or upgrade your OpenAI plan.

### ❌ Agent is slow or timing out

**Solution:** 
1. Switch to `gpt-3.5-turbo` (faster)
2. Check your internet connection
3. Verify OpenAI API status

## Next Steps

Now that it's running:

1. **Read the docs:**
   - [README.md](README.md) - Full documentation
   - [ARCHITECTURE.md](ARCHITECTURE.md) - System design

2. **Explore the code:**
   - `menu.py` - Menu and allergen system
   - `agent.py` - Main AI agent
   - `tools.py` - LangChain tools
   - `multi_agent.py` - Multi-agent system

3. **Customize:**
   - Add your own menu items
   - Create custom tools
   - Modify the agent prompt
   - Add new features

4. **Test features:**
   - Allergen safety checking
   - Personalized recommendations
   - Multi-agent workflow
   - Order history tracking

## Common Use Cases

### Use Case 1: Test Allergen Safety

```python
python -c "
from agent import create_restaurant_agent
from customer_db import customer_db

# Create customer with dairy allergy
customer_db.create_customer(
    customer_id='test_allergy',
    name='Allergy Test',
    allergens=['dairy']
)

# Start agent
agent = create_restaurant_agent()
agent.start_session('test_allergy')

# Try to order pizza (contains dairy)
response = agent.chat('I want Margherita Pizza')
print(response)  # Should warn about dairy!
"
```

### Use Case 2: Test Recommendations

```python
python -c "
from agent import create_restaurant_agent
from customer_db import customer_db

agent = create_restaurant_agent()
agent.start_session('test_allergy')
response = agent.chat('What do you recommend?')
print(response)  # Should show safe items only
"
```

### Use Case 3: Multi-Agent System

```python
python multi_agent.py
```

This demonstrates:
- Kitchen order queue
- Billing and receipts
- Multi-agent coordination

## Performance Tips

1. **Use GPT-3.5-turbo** for development (faster, cheaper)
2. **Use GPT-4** for production (better quality)
3. **Enable verbose=False** in agent creation for cleaner output
4. **Cache customer context** for faster responses

## Getting Help

1. **Check the examples:** `python examples.py`
2. **Review the code:** All files have extensive comments
3. **Test individual modules:** Each .py file has a `__main__` block
4. **Read ARCHITECTURE.md:** Understand how it works

## What You've Built

Congratulations! You now have a fully functional:

- 🤖 Conversational AI agent with LangChain
- 🧠 Customer memory system with vector search
- ⚠️ Safety-first allergen checking
- 💡 Personalized recommendations
- 📊 Order tracking and history
- 🌐 REST API backend
- 💻 Interactive CLI
- 🏪 Multi-agent system

**Total Lines of Code:** ~2,500 lines of production-quality Python

**Technologies Used:**
- LangChain (Agent framework)
- OpenAI GPT (Language model)
- Chroma (Vector database)
- FastAPI (Web framework)
- Pydantic (Data validation)
- Rich (Terminal UI)

## Ready to Deploy?

See [README.md](README.md) for production deployment guidance including:
- Database migration (JSON → PostgreSQL)
- Scaling strategies
- Security hardening
- Monitoring and logging

---

**Enjoy building with AI! 🚀**
