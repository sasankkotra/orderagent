# 🏗️ Architecture Documentation

## System Overview

The Restaurant Order Agent is a production-quality AI system built with LangChain, demonstrating advanced patterns for building conversational AI agents with memory, safety constraints, and multi-agent coordination.

## Core Architecture Principles

### 1. **Safety-First Design**

The system is built around the principle that **customer safety is non-negotiable**:

```python
# Every recommendation goes through allergen checking
def check_allergens(item_name: str, customer_id: str) -> str:
    """CRITICAL: Always use this before recommending any dish!"""
    customer = customer_db.get_customer(customer_id)
    item = menu.get_item_by_name(item_name)
    
    result = menu.check_allergens(item.id, customer.allergens)
    
    if not result["safe"]:
        return f"⚠️ DANGER! {item.name} contains {result['conflicts']}!"
```

**Safety Mechanisms:**
- Mandatory allergen checks before recommendations
- Double validation before order placement
- Tool-level enforcement (not just prompt reliance)
- Explicit conflict warnings in prompts

### 2. **Memory Architecture**

The system implements a **three-tier memory hierarchy**:

```
┌──────────────────────────────────────────────────────┐
│         Tier 1: Conversation Memory                  │
│  (Short-term, session-scoped, LangChain Buffer)      │
│  └─> Maintains chat context within a session         │
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│         Tier 2: Customer Profile                     │
│  (Structured data, persistent JSON)                  │
│  └─> Allergens, preferences, order history           │
└──────────────────────────────────────────────────────┘
                        ↓
┌──────────────────────────────────────────────────────┐
│         Tier 3: Vector Memory                        │
│  (Semantic search, Chroma vector DB)                 │
│  └─> Searchable interaction history                  │
└──────────────────────────────────────────────────────┘
```

**Why Three Tiers?**

1. **Conversation Memory**: Fast access to recent context
2. **Customer Profile**: Reliable structured data for critical info
3. **Vector Memory**: Semantic search across all interactions

### 3. **LangChain Agent Pattern**

The agent uses **OpenAI Function Calling** through LangChain:

```python
# Agent creation with tools
agent = create_openai_functions_agent(
    llm=llm,
    tools=tools,  # List of LangChain tools
    prompt=prompt_template
)

# Executor manages tool calling
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=verbose
)
```

**Flow:**
1. User message → Agent
2. Agent decides which tool(s) to use
3. Tools execute and return results
4. Agent synthesizes response
5. Response returned to user

### 4. **Tool-Centric Design**

All operations are **explicit tools** with validated inputs:

```python
@tool("search_menu", args_schema=MenuSearchInput)
def search_menu(query: str) -> str:
    """Search the restaurant menu..."""
    results = menu.search_menu(query)
    return formatted_results
```

**Benefits:**
- Clear interface for LLM
- Input validation via Pydantic
- Testable in isolation
- Reusable across agents

## Component Deep Dive

### Menu System (`menu.py`)

**Design Pattern: Domain Model**

```python
class MenuItem(BaseModel):
    """Pydantic model ensures data integrity"""
    id: str
    name: str
    ingredients: List[str]
    allergens: List[str]  # Critical for safety
    dietary_tags: List[DietaryCategory]
    # ... other fields

class RestaurantMenu:
    """Business logic for menu operations"""
    def check_allergens(item_id, customer_allergens):
        """Core safety function"""
        # Returns detailed conflict information
```

**Key Features:**
- Immutable menu items (Pydantic models)
- Rich allergen metadata
- Multiple search dimensions
- Safety-focused API

### Customer Database (`customer_db.py`)

**Design Pattern: Repository + Active Record**

```python
class CustomerDatabase:
    """Repository for customer data"""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self.customers: Dict[str, CustomerProfile] = {}
        self._load_database()  # Load from disk
    
    def _save_database(self):
        """Automatic persistence"""
        with open(self.db_path, 'w') as f:
            json.dump(data, f, indent=2)
```

**Features:**
- JSON persistence (easy to inspect/debug)
- Automatic preference learning
- Order history tracking
- Type-safe with Pydantic

**Preference Learning:**
```python
def _update_preferences_from_order(customer, items):
    """Learn from behavior"""
    # Track frequency
    item_frequency = {}
    for order in customer.order_history:
        for item in order.items:
            item_frequency[item.item_name] += 1
    
    # Auto-detect favorites (3+ orders)
    favorites = [item for item, count in item_frequency.items() if count >= 3]
    customer.preferences.favorite_dishes = favorites
```

### Memory Manager (`memory.py`)

**Design Pattern: Facade + Strategy**

```python
class RestaurantMemoryManager:
    """Unified interface to multiple memory systems"""
    
    def __init__(self, customer_db, persist_directory):
        # Conversation memory (per session)
        self.conversation_memories: Dict[str, ConversationBufferMemory] = {}
        
        # Vector store (semantic search)
        self.vector_store = Chroma(...)
        
        # Customer database (structured data)
        self.customer_db = customer_db
```

**Memory Operations:**

1. **Store Interaction:**
```python
def store_interaction(customer_id, interaction_type, content, metadata):
    """Store in vector DB for semantic search"""
    document = Document(
        page_content=content,
        metadata={
            "customer_id": customer_id,
            "interaction_type": interaction_type,
            "timestamp": datetime.now().isoformat(),
            **metadata
        }
    )
    self.vector_store.add_documents([document])
```

2. **Semantic Search:**
```python
def search_customer_history(customer_id, query, k=5):
    """Find relevant past interactions"""
    results = self.vector_store.similarity_search(
        query,
        k=k,
        filter={"customer_id": customer_id}  # Customer-scoped
    )
    return results
```

3. **Context Building:**
```python
def get_customer_context(customer_id):
    """Aggregate context for agent"""
    # Structured data from database
    profile = self.customer_db.get_customer_summary(customer_id)
    
    # Semantic search for recent interactions
    interactions = self.search_customer_history(customer_id, "recent orders")
    
    # Combine into rich context
    return f"{profile}\n\nRecent Interactions:\n{interactions}"
```

### LangChain Tools (`tools.py`)

**Design Pattern: Command Pattern**

Each tool is a **self-contained command** with:
- Clear purpose
- Validated inputs
- Consistent return format

**Tool Structure:**
```python
class ToolInput(BaseModel):
    """Pydantic schema for validation"""
    param1: str = Field(description="What this param does")
    param2: Optional[int] = Field(None, description="Optional param")

@tool("tool_name", args_schema=ToolInput)
def tool_function(param1: str, param2: Optional[int] = None) -> str:
    """
    Clear description that the LLM reads.
    Explains when and how to use this tool.
    """
    # Implementation
    return formatted_result
```

**Critical Tools:**

1. **Allergen Checking** (Safety)
2. **Customer Info** (Context)
3. **Recommendations** (Personalization)
4. **Order Placement** (Transaction)

### Main Agent (`agent.py`)

**Design Pattern: Facade + Template Method**

```python
class RestaurantAgent:
    """High-level interface to agent system"""
    
    def start_session(self, customer_id) -> str:
        """Template: Setup → Greet → Ready"""
        # Load customer
        customer = self.customer_db.get_customer(customer_id)
        
        # Get conversation memory
        memory = self.memory_manager.get_conversation_memory(session_id)
        
        # Generate personalized greeting
        greeting = self._generate_greeting(customer)
        
        return greeting
    
    def chat(self, message: str) -> str:
        """Template: Prepare → Execute → Store"""
        # Get customer context
        context = self.memory_manager.get_customer_context(customer_id)
        
        # Run agent with tools
        response = self.agent_executor.invoke({
            "input": message,
            "chat_history": memory.chat_memory.messages
        })
        
        # Store interaction
        memory.chat_memory.add_user_message(message)
        memory.chat_memory.add_ai_message(response)
        
        return response
```

**Prompt Engineering:**

```python
RESTAURANT_AGENT_PROMPT = """
You are a friendly and professional AI waiter.

1. **Customer Safety (TOP PRIORITY)**:
   - ALWAYS check customer allergens before recommending ANY dish
   - Use the check_allergens tool for EVERY dish recommendation
   - NEVER recommend items containing customer allergens

2. **Personalized Service**:
   - Greet returning customers warmly by name
   - Reference their past orders and preferences

...
"""
```

**Why This Prompt Works:**
- Clear priorities (safety first)
- Explicit tool usage instructions
- Behavioral guidelines
- Examples of good responses

### FastAPI Backend (`api.py`)

**Design Pattern: MVC + Dependency Injection**

```python
# Dependency injection for agent
def get_agent() -> RestaurantAgent:
    """Singleton agent instance"""
    global agent_instance
    if agent_instance is None:
        agent_instance = create_restaurant_agent()
    return agent_instance

# Endpoint with dependency
@app.post("/chat")
async def chat(
    request: ChatMessage,
    agent: RestaurantAgent = Depends(get_agent)  # DI here
):
    response = agent.chat(request.message)
    return ChatResponse(response=response, ...)
```

**RESTful Design:**

```
GET  /menu              → Read menu
GET  /menu/safe/:id     → Read safe items for customer
POST /customers         → Create customer
POST /sessions/start    → Create session
POST /chat              → Create message
GET  /stats             → Read statistics
```

### Multi-Agent System (`multi_agent.py`)

**Design Pattern: Orchestrator + Specialized Agents**

```
┌─────────────────────────────────────┐
│   RestaurantOrchestrator            │
│   (Coordinates workflow)             │
└───┬───────────┬───────────┬─────────┘
    │           │           │
    ▼           ▼           ▼
┌───────┐  ┌────────┐  ┌─────────┐
│Waiter │  │Kitchen │  │Billing  │
│Agent  │  │Agent   │  │Agent    │
└───────┘  └────────┘  └─────────┘
```

**Why Multi-Agent?**
- **Separation of Concerns**: Each agent has one job
- **Scalability**: Can scale agents independently
- **Realism**: Mirrors real restaurant workflow
- **Extensibility**: Easy to add new agents

**Agent Coordination:**
```python
def process_order_workflow(order_id, customer_id, items):
    """Orchestrate across agents"""
    # 1. Waiter validates order
    customer = customer_db.get_customer(customer_id)
    
    # 2. Send to kitchen
    kitchen_response = kitchen_agent.receive_order(
        order_id, customer.name, items
    )
    
    # 3. Start cooking
    kitchen_agent.start_cooking(order_id)
    
    # 4. Return status
    return {
        "order_id": order_id,
        "kitchen_status": kitchen_response,
        ...
    }
```

## Data Flow Patterns

### Order Placement Flow

```
User: "I'll have the Pizza"
  |
  v
[Agent receives message]
  |
  v
[Agent uses check_allergens tool]
  |
  v
[Tool queries Menu + Customer DB]
  |
  v
[Returns: Safe/Unsafe]
  |
  v
[Agent decides: Recommend or Warn]
  |
  v
[If safe and confirmed → use place_order tool]
  |
  v
[Tool creates Order in Customer DB]
  |
  v
[Tool stores interaction in Vector DB]
  |
  v
[Returns confirmation to user]
```

### Memory Retrieval Flow

```
Agent needs context for customer
  |
  v
[RestaurantMemoryManager.get_customer_context()]
  |
  ├─> [Customer DB: Get profile]
  |   └─> Returns: Allergens, preferences, order history
  |
  ├─> [Vector DB: Semantic search]
  |   └─> Returns: Recent interactions, notes
  |
  └─> [Combine into rich context string]
      |
      v
[Return to agent as system context]
```

## Design Decisions & Tradeoffs

### 1. JSON vs Relational Database

**Decision:** Use JSON for customer database

**Pros:**
- Simple setup (no DB server)
- Human-readable
- Easy to inspect/debug
- Version control friendly

**Cons:**
- Not suitable for high concurrency
- Limited query capabilities
- No transactions

**When to Switch:** Production deployment with >1000 customers or concurrent writes

### 2. Chroma vs Other Vector DBs

**Decision:** Use Chroma for vector storage

**Pros:**
- Easy local setup
- No external dependencies
- Good for development
- Persistent storage

**Cons:**
- Limited scalability
- No hosted option
- Basic filtering

**Alternatives:** 
- Pinecone (hosted, scalable)
- Weaviate (more features)
- FAISS (in-memory, fast)

### 3. GPT-3.5 vs GPT-4

**Decision:** Support both, default to GPT-3.5

**GPT-3.5:**
- Faster responses
- Lower cost
- Good for straightforward tasks

**GPT-4:**
- Better reasoning
- More reliable tool usage
- Better at complex scenarios

**Recommendation:** GPT-4 for production, GPT-3.5 for development

### 4. Function Calling vs ReAct

**Decision:** Use OpenAI Function Calling

**Function Calling:**
- More reliable tool selection
- Structured outputs
- Native OpenAI support

**ReAct:**
- Model-agnostic
- More flexible
- Better for reasoning chains

## Scaling Considerations

### Horizontal Scaling

```python
# Replace in-memory agent with stateless design
class StatelessRestaurantAgent:
    def __init__(self):
        # No session state in agent
        pass
    
    def chat(self, session_id: str, message: str):
        # Load session from Redis/DB
        session = session_store.get(session_id)
        
        # Process
        response = self.agent_executor.invoke(...)
        
        # Save session
        session_store.set(session_id, session)
        
        return response
```

### Database Scaling

```python
# Switch to SQLAlchemy + PostgreSQL
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

class CustomerRepository:
    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)
        self.Session = sessionmaker(bind=self.engine)
    
    def get_customer(self, customer_id: str):
        session = self.Session()
        customer = session.query(Customer).filter_by(id=customer_id).first()
        session.close()
        return customer
```

### Caching Layer

```python
# Add Redis for session caching
import redis

class CachedMemoryManager:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    def get_customer_context(self, customer_id: str):
        # Try cache first
        cached = self.redis.get(f"context:{customer_id}")
        if cached:
            return json.loads(cached)
        
        # Build context
        context = self._build_context(customer_id)
        
        # Cache for 5 minutes
        self.redis.setex(
            f"context:{customer_id}",
            300,
            json.dumps(context)
        )
        
        return context
```

## Security Considerations

### Input Validation

All inputs validated with Pydantic:
```python
class ChatMessage(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=2000)
```

### API Authentication

Add JWT authentication:
```python
from fastapi.security import HTTPBearer

security = HTTPBearer()

@app.post("/chat")
async def chat(
    request: ChatMessage,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # Verify JWT
    token = verify_jwt(credentials.credentials)
    # Process request
```

### Data Privacy

- Encrypt customer data at rest
- Use HTTPS for API
- Implement GDPR compliance (data deletion)
- Audit logging for access

## Testing Strategy

### Unit Tests
```python
def test_allergen_checking():
    menu = RestaurantMenu()
    result = menu.check_allergens("main_001", ["dairy"])
    assert not result["safe"]
    assert "dairy" in result["conflicts"]
```

### Integration Tests
```python
def test_full_order_flow():
    agent = create_restaurant_agent()
    agent.start_session("test_customer")
    response = agent.chat("I'll have the Pizza")
    assert "allergen" in response.lower()
```

### End-to-End Tests
```python
from fastapi.testclient import TestClient

def test_api_order_flow():
    client = TestClient(app)
    # Create customer
    r1 = client.post("/customers", json={...})
    # Start session
    r2 = client.post("/sessions/start", json={...})
    # Send message
    r3 = client.post("/chat", json={...})
    assert r3.status_code == 200
```

## Future Enhancements

1. **Voice Integration**: Add speech-to-text/text-to-speech
2. **Multi-language**: Support for different languages
3. **Advanced Recommendations**: ML-based recommendation engine
4. **Inventory Management**: Track ingredient availability
5. **Table Management**: Seating and reservation system
6. **Loyalty Program**: Points and rewards
7. **Analytics Dashboard**: Business intelligence
8. **Mobile App**: Native iOS/Android apps

## Conclusion

This architecture demonstrates production-quality patterns for building AI agents:

- **Safety-first design** with multiple validation layers
- **Hierarchical memory** for different use cases
- **Tool-centric** for reliability and testability
- **Multi-agent** for scalability and separation of concerns
- **API-first** for integration flexibility

The system is designed to be both **immediately useful** and **production-ready** with clear paths for scaling, security, and feature enhancement.
