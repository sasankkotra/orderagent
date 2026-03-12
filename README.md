# 🍽️ AI Restaurant Order Agent

A complete AI-powered restaurant order-taking system built with **LangChain**, **OpenAI**, and **FastAPI**. This system features intelligent customer memory management, allergen checking, personalized recommendations, and multi-agent coordination.

## ✨ Features

### Core Capabilities
- **🤖 Conversational AI Agent**: Natural language order taking using LangChain and OpenAI
- **🧠 Customer Memory**: Remembers allergies, dietary restrictions, preferences, and past orders
- **⚠️ Allergen Safety**: Automatically checks menu items against customer allergies
- **💡 Smart Recommendations**: Personalized dish suggestions based on order history
- **📊 Vector Database**: Semantic search of customer interactions using Chroma
- **🔧 LangChain Tools**: Modular tools for menu lookup, allergen checking, and order placement
- **🌐 REST API**: Full FastAPI backend for integration
- **💻 Interactive CLI**: Beautiful command-line interface using Rich

### Advanced Features
- **Multi-Agent System**: Specialized agents for waiter, kitchen, and billing roles
- **Order Tracking**: Real-time kitchen queue management
- **Automated Billing**: Smart receipt generation with tax and tip calculations
- **Preference Learning**: Automatically detects favorite dishes from order patterns
- **Conversation Memory**: Maintains context throughout customer interactions

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     User Interface Layer                     │
│  ┌─────────────────┐              ┌─────────────────┐       │
│  │   CLI (Rich)    │              │  FastAPI REST   │       │
│  └────────┬────────┘              └────────┬────────┘       │
└───────────┼──────────────────────────────┼─────────────────┘
            │                              │
┌───────────┼──────────────────────────────┼─────────────────┐
│           │         Agent Layer          │                 │
│  ┌────────▼────────┐         ┌──────────▼──────────┐      │
│  │ Restaurant Agent│         │  Multi-Agent System │      │
│  │  (LangChain)    │         │  (Waiter/Kitchen/   │      │
│  │                 │         │   Billing)          │      │
│  └────────┬────────┘         └──────────┬──────────┘      │
└───────────┼──────────────────────────────┼─────────────────┘
            │                              │
┌───────────┼──────────────────────────────┼─────────────────┐
│           │         Tools Layer          │                 │
│  ┌────────▼──────────────────────────────▼──────────┐     │
│  │  LangChain Tools (search, check, recommend)      │     │
│  └────────┬─────────────────────────────────────────┘     │
└───────────┼─────────────────────────────────────────────────┘
            │
┌───────────┼─────────────────────────────────────────────────┐
│           │         Data Layer                              │
│  ┌────────▼────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Customer DB    │  │ Menu System  │  │ Vector Store │  │
│  │   (JSON)        │  │   (Python)   │  │   (Chroma)   │  │
│  └─────────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
orderagent/
├── menu.py                 # Restaurant menu with ingredients and allergens
├── customer_db.py          # Customer database and profile management
├── memory.py               # LangChain memory + vector database integration
├── tools.py                # LangChain tools for the AI agent
├── agent.py                # Main LangChain agent implementation
├── api.py                  # FastAPI REST API backend
├── main.py                 # Interactive CLI interface
├── multi_agent.py          # Multi-agent system (Kitchen, Billing)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── .gitignore             # Git ignore rules
└── data/                  # Data storage directory
    ├── customers.json     # Customer database (auto-created)
    └── chroma_db/         # Vector database (auto-created)
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.9 or higher
- OpenAI API key
- pip or conda package manager

### 2. Installation

```bash
# Clone or navigate to the project directory
cd orderagent

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-3.5-turbo  # or gpt-4 for better results
```

### 4. Run the Application

#### Option A: Interactive CLI

```bash
python main.py
```

This launches an interactive terminal interface where you can:
- Create customer profiles
- Start conversation sessions
- Place orders conversationally
- View menu and statistics

#### Option B: FastAPI Server

```bash
python api.py
```

Or using uvicorn:

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

Access the API at:
- API: `http://localhost:8000`
- Interactive docs: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`

## 💡 Usage Examples

### Example 1: CLI Conversation

```
╔═══════════════════════════════════════════════════════════╗
║          🍽️  AI RESTAURANT ORDER AGENT  🍽️              ║
╚═══════════════════════════════════════════════════════════╝

AGENT: Welcome back, Alice Johnson! It's great to see you again.
       ⚠️ I have your allergen information on file: dairy, nuts.
       I'll make sure all recommendations are safe for you.

CUSTOMER: Hi! What vegetarian options do you have?

AGENT: Great question! Let me show you our vegetarian options that
       are safe for your allergies...
       
       1. ✅ Bruschetta - $8.99
          Grilled bread with tomatoes, garlic, and fresh basil
       
       2. ✅ Vegetable Stir Fry - $13.99
          Mixed vegetables with tofu in savory sauce over rice
       
       3. ✅ Spring Rolls - $7.99
          Crispy vegetable spring rolls with sweet chili sauce
       
       All of these are dairy-free and nut-free! 😊

CUSTOMER: I'll take the Vegetable Stir Fry and a Fresh Lemonade.

AGENT: Perfect choice! Let me confirm your order:
       • Vegetable Stir Fry - $13.99
       • Fresh Lemonade - $3.99
       
       Total: $17.98
       
       Both items are safe for your allergies. Shall I place this order?

CUSTOMER: Yes, please!

AGENT: ✅ Order confirmed for Alice Johnson!
       
       Order ID: ORD_cust_001_1
       Estimated preparation time: 18 minutes
       
       Thank you! Your food will be ready shortly. 🍽️
```

### Example 2: API Usage

#### Create a Customer

```bash
curl -X POST "http://localhost:8000/customers" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust_001",
    "name": "Alice Johnson",
    "email": "alice@example.com",
    "allergens": ["dairy", "nuts"]
  }'
```

#### Start a Session

```bash
curl -X POST "http://localhost:8000/sessions/start" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust_001"
  }'
```

Response:
```json
{
  "session_id": "session_cust_001_1234567890",
  "customer_id": "cust_001",
  "customer_name": "Alice Johnson",
  "active": true
}
```

#### Send a Message

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session_cust_001_1234567890",
    "message": "What do you recommend?"
  }'
```

#### Get Safe Menu Items

```bash
curl -X GET "http://localhost:8000/menu/safe/cust_001"
```

### Example 3: Python SDK Usage

```python
from agent import create_restaurant_agent
from customer_db import customer_db

# Create agent
agent = create_restaurant_agent(model_name="gpt-3.5-turbo")

# Create customer
customer = customer_db.create_customer(
    customer_id="cust_001",
    name="Alice Johnson",
    allergens=["dairy", "nuts"]
)

# Start session
greeting = agent.start_session("cust_001")
print(greeting)

# Chat
response = agent.chat("What appetizers do you have?")
print(response)

response = agent.chat("I'll take the Spring Rolls")
print(response)

# End session
farewell = agent.end_session()
print(farewell)
```

### Example 4: Multi-Agent System

```python
from multi_agent import RestaurantOrchestrator
from customer_db import customer_db, OrderItem

# Create orchestrator
orchestrator = RestaurantOrchestrator()

# Process order through kitchen
workflow = orchestrator.process_order_workflow(
    order_id="ORD_001",
    customer_id="cust_001",
    items=["Margherita Pizza", "Caesar Salad"]
)
print(f"Kitchen Status: {workflow['kitchen_status']}")

# Check restaurant status
status = orchestrator.get_restaurant_status()
print(f"Active Orders: {status['kitchen']['active_orders']}")

# Complete order and generate bill
completion = orchestrator.complete_order_workflow(
    order_id="ORD_001",
    customer_id="cust_001",
    tip_percentage=0.20
)
print(completion["receipt"])
```

## 🧩 Component Breakdown

### 1. **menu.py** - Restaurant Menu System

Manages menu items with complete ingredient and allergen information.

**Key Classes:**
- `MenuItem`: Menu item with ingredients, allergens, dietary tags
- `RestaurantMenu`: Menu manager with search and filtering

**Features:**
- Allergen checking
- Dietary preference filtering
- Safe alternatives lookup
- Ingredient search

### 2. **customer_db.py** - Customer Database

Persistent customer profile management with JSON storage.

**Key Classes:**
- `CustomerProfile`: Complete customer information
- `CustomerPreferences`: Dietary preferences and favorites
- `Order`: Order history tracking
- `CustomerDatabase`: Database manager

**Features:**
- Automatic preference learning
- Order history tracking
- Allergen management
- JSON persistence

### 3. **memory.py** - LangChain Memory Integration

Combines LangChain memory with Chroma vector database for semantic search.

**Key Classes:**
- `RestaurantMemoryManager`: Memory orchestration

**Features:**
- Conversation buffer memory
- Vector store for semantic search
- Customer context aggregation
- Interaction history tracking

### 4. **tools.py** - LangChain Tools

Defines tools that the AI agent can use.

**Available Tools:**
1. `search_menu`: Search menu by keyword
2. `check_allergens`: Verify dish safety for customer
3. `get_customer_info`: Retrieve customer profile
4. `get_recommendations`: Get personalized suggestions
5. `place_order`: Finalize and save order
6. `get_full_menu`: Display complete menu
7. `get_menu_by_category`: Filter by category
8. `update_customer_preference`: Save new preferences
9. `add_allergen`: Add allergen to profile

### 5. **agent.py** - Main AI Agent

LangChain agent with OpenAI function calling.

**Key Features:**
- Conversational order taking
- Automatic allergen checking
- Personalized greetings
- Tool orchestration
- Safety-first design

### 6. **api.py** - FastAPI Backend

REST API for external integrations.

**Endpoints:**
- `POST /customers`: Create customer
- `GET /customers/{id}`: Get customer profile
- `GET /menu`: Get full menu
- `POST /sessions/start`: Start conversation
- `POST /chat`: Send message to agent
- `GET /stats`: System statistics

### 7. **multi_agent.py** - Multi-Agent System

Specialized agents for different restaurant roles.

**Agents:**
- `KitchenAgent`: Order queue and preparation tracking
- `BillingAgent`: Payment processing and receipt generation
- `RestaurantOrchestrator`: Coordinates all agents

## 🔧 Configuration

### Environment Variables

```env
# OpenAI Configuration
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-3.5-turbo  # or gpt-4

# Application Settings
APP_NAME=RestaurantOrderAgent
LOG_LEVEL=INFO

# Vector Database
VECTOR_DB_TYPE=chroma
CHROMA_PERSIST_DIRECTORY=./data/chroma_db

# Customer Database
CUSTOMER_DB_PATH=./data/customers.json
```

### Model Selection

- **gpt-3.5-turbo**: Fast, cost-effective, good for most use cases
- **gpt-4**: More intelligent, better reasoning, higher cost
- **gpt-4-turbo**: Balance of speed and capability

## 🎯 Key Design Patterns

### 1. Safety-First Architecture

The system prioritizes customer safety:
- **Double-check allergens** before every recommendation
- **Explicit confirmation** before placing orders
- **Proactive warnings** about allergen conflicts
- **Tool-enforced validation** at multiple levels

### 2. Memory Hierarchy

Three levels of memory:
1. **Conversation Memory**: Short-term chat history (per session)
2. **Customer Profile**: Structured data (persistent JSON)
3. **Vector Memory**: Semantic search of interactions (Chroma)

### 3. Tool-Centric Design

The agent uses **LangChain Tools** for all operations:
- Explicit tool definitions
- Validated inputs with Pydantic
- Clear documentation for the LLM
- Separation of concerns

### 4. Multi-Agent Coordination

Specialized agents communicate through the orchestrator:
- **Waiter Agent**: Customer-facing interactions
- **Kitchen Agent**: Order preparation and timing
- **Billing Agent**: Financial transactions

## 📊 Data Flow

### Order Placement Flow

```
Customer Input
     ↓
Restaurant Agent (LangChain)
     ↓
check_allergens tool → Menu System
     ↓                      ↓
place_order tool    →   Customer DB
     ↓                      ↓
Kitchen Agent       ←   Order Created
     ↓
Billing Agent
     ↓
Receipt Generated
```

### Memory Flow

```
Customer Message
     ↓
Conversation Memory (Buffer)
     ↓
Agent Processes with Tools
     ↓
Response Generated
     ↓
Store in Vector DB (Semantic)
     ↓
Update Customer Profile (Structured)
```

## 🧪 Testing

### Run Individual Modules

```bash
# Test menu system
python menu.py

# Test customer database
python customer_db.py

# Test memory system
python memory.py

# Test tools
python tools.py

# Test agent
python agent.py

# Test multi-agent
python multi_agent.py
```

### Test API Endpoints

```bash
# Run server
python api.py

# In another terminal, test endpoints
curl http://localhost:8000/
curl http://localhost:8000/menu
curl http://localhost:8000/stats
```

## 🚀 Advanced Usage

### Custom Menu Items

Modify `menu.py` to add your own menu items:

```python
MenuItem(
    id="custom_001",
    name="Custom Dish",
    description="Your description",
    price=19.99,
    category="Main Course",
    ingredients=["ingredient1", "ingredient2"],
    allergens=["allergen1"],
    dietary_tags=[DietaryCategory.VEGETARIAN],
    calories=500,
    preparation_time=20
)
```

### Custom Tools

Add new tools in `tools.py`:

```python
@tool("your_tool_name")
def your_custom_tool(input: str) -> str:
    """Tool description for the LLM"""
    # Your logic here
    return result
```

### Agent Customization

Modify the system prompt in `agent.py`:

```python
RESTAURANT_AGENT_PROMPT = """
Your custom instructions here...
"""
```

## 📈 Production Considerations

### Scaling

1. **Database**: Replace JSON with PostgreSQL/MongoDB
2. **Vector Store**: Use hosted Chroma or Pinecone
3. **Caching**: Add Redis for session management
4. **Load Balancing**: Use multiple agent instances
5. **Queue System**: Celery for kitchen operations

### Security

1. **API Authentication**: Add JWT/OAuth
2. **Input Validation**: Enhance Pydantic models
3. **Rate Limiting**: Protect against abuse
4. **Data Encryption**: Encrypt customer data
5. **PCI Compliance**: For payment processing

### Monitoring

1. **Logging**: Structured logging with timestamps
2. **Metrics**: Track response times, errors
3. **Tracing**: LangSmith for agent debugging
4. **Alerts**: Set up error notifications

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- [ ] Voice ordering integration
- [ ] Multi-language support
- [ ] Mobile app integration
- [ ] Recommendation ML model
- [ ] Loyalty program
- [ ] Table management
- [ ] Reservation system

## 📝 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

Built with:
- **LangChain**: Agent framework and tools
- **OpenAI**: GPT models for intelligence
- **FastAPI**: Modern Python web framework
- **Chroma**: Vector database for semantic search
- **Pydantic**: Data validation
- **Rich**: Beautiful terminal output

## 📧 Support

For questions or issues:
1. Check the examples in this README
2. Review the inline code documentation
3. Test individual modules
4. Check FastAPI docs at `/docs`

---

**Built with ❤️ for restaurant automation**
