"""
FastAPI Backend for Restaurant Order Agent
Provides REST API endpoints for customer interactions and order management.
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

from agent import RestaurantAgent, create_restaurant_agent
from customer_db import CustomerDatabase, customer_db, CustomerProfile
from menu import RestaurantMenu, restaurant_menu, MenuItem
from memory import RestaurantMemoryManager, create_memory_manager

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Restaurant Order Agent API",
    description="AI-powered restaurant order taking system with customer memory",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
agent_instance: Optional[RestaurantAgent] = None
active_sessions: Dict[str, str] = {}  # session_id -> customer_id


# Pydantic models for API
class CustomerCreate(BaseModel):
    """Request model for creating a customer"""
    customer_id: str = Field(..., description="Unique customer identifier")
    name: str = Field(..., description="Customer name")
    email: Optional[str] = Field(None, description="Customer email")
    phone: Optional[str] = Field(None, description="Customer phone")
    allergens: Optional[List[str]] = Field(default_factory=list, description="List of allergens")


class SessionStart(BaseModel):
    """Request model for starting a session"""
    customer_id: str = Field(..., description="Customer ID")


class ChatMessage(BaseModel):
    """Request model for chat message"""
    session_id: str = Field(..., description="Active session ID")
    message: str = Field(..., description="Customer message")


class ChatResponse(BaseModel):
    """Response model for chat"""
    response: str = Field(..., description="Agent response")
    session_id: str = Field(..., description="Session ID")
    timestamp: str = Field(..., description="Response timestamp")


class SessionInfo(BaseModel):
    """Session information response"""
    session_id: str
    customer_id: str
    customer_name: str
    active: bool


# Dependency to get agent instance
def get_agent() -> RestaurantAgent:
    """Get or create the restaurant agent instance"""
    global agent_instance
    if agent_instance is None:
        agent_instance = create_restaurant_agent(
            model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=0.7,
            verbose=False
        )
    return agent_instance


# Health check endpoint
@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "status": "online",
        "service": "Restaurant Order Agent",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }


# Customer management endpoints
@app.post("/customers", response_model=Dict[str, Any])
async def create_customer(customer: CustomerCreate):
    """Create a new customer profile"""
    try:
        profile = customer_db.create_customer(
            customer_id=customer.customer_id,
            name=customer.name,
            email=customer.email,
            phone=customer.phone,
            allergens=customer.allergens
        )
        return {
            "success": True,
            "customer": profile.model_dump(),
            "message": f"Customer {customer.name} created successfully"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@app.get("/customers/{customer_id}", response_model=Dict[str, Any])
async def get_customer(customer_id: str):
    """Get customer profile by ID"""
    customer = customer_db.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    
    return {
        "success": True,
        "customer": customer.model_dump(),
        "summary": customer_db.get_customer_summary(customer_id)
    }


@app.get("/customers", response_model=Dict[str, Any])
async def list_customers():
    """List all customers"""
    customers = customer_db.get_all_customers()
    return {
        "success": True,
        "count": len(customers),
        "customers": [c.model_dump() for c in customers]
    }


@app.post("/customers/{customer_id}/allergens")
async def add_customer_allergen(customer_id: str, allergen: str):
    """Add an allergen to customer profile"""
    success = customer_db.add_allergen(customer_id, allergen)
    if not success:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    
    return {
        "success": True,
        "message": f"Added allergen '{allergen}' to customer {customer_id}"
    }


# Menu endpoints
@app.get("/menu", response_model=Dict[str, Any])
async def get_menu():
    """Get full menu"""
    items = restaurant_menu.get_all_items()
    return {
        "success": True,
        "categories": restaurant_menu.categories,
        "items": [item.model_dump() for item in items]
    }


@app.get("/menu/categories/{category}", response_model=Dict[str, Any])
async def get_menu_by_category(category: str):
    """Get menu items by category"""
    items = restaurant_menu.get_items_by_category(category)
    if not items:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")
    
    return {
        "success": True,
        "category": category,
        "items": [item.model_dump() for item in items]
    }


@app.get("/menu/search", response_model=Dict[str, Any])
async def search_menu(query: str):
    """Search menu items"""
    items = restaurant_menu.search_menu(query)
    return {
        "success": True,
        "query": query,
        "count": len(items),
        "items": [item.model_dump() for item in items]
    }


@app.get("/menu/safe/{customer_id}", response_model=Dict[str, Any])
async def get_safe_menu(customer_id: str, category: Optional[str] = None):
    """Get safe menu items for customer (filtered by allergens)"""
    customer = customer_db.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    
    safe_items = restaurant_menu.find_safe_alternatives(customer.allergens, category)
    
    return {
        "success": True,
        "customer_id": customer_id,
        "allergens": customer.allergens,
        "category": category,
        "safe_items": [item.model_dump() for item in safe_items]
    }


# Session and chat endpoints
@app.post("/sessions/start", response_model=SessionInfo)
async def start_session(request: SessionStart, agent: RestaurantAgent = Depends(get_agent)):
    """Start a new conversation session"""
    customer = customer_db.get_customer(request.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer {request.customer_id} not found")
    
    # Generate session ID
    session_id = f"session_{request.customer_id}_{datetime.now().timestamp()}"
    
    # Start agent session
    greeting = agent.start_session(request.customer_id, session_id)
    
    # Store active session
    active_sessions[session_id] = request.customer_id
    
    return SessionInfo(
        session_id=session_id,
        customer_id=request.customer_id,
        customer_name=customer.name,
        active=True
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatMessage, agent: RestaurantAgent = Depends(get_agent)):
    """Send a message to the agent"""
    # Verify session exists
    if request.session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    
    customer_id = active_sessions[request.session_id]
    
    # Ensure agent session is active
    if agent.current_session_id != request.session_id:
        agent.start_session(customer_id, request.session_id)
    
    try:
        # Get agent response
        response = agent.chat(request.message)
        
        return ChatResponse(
            response=response,
            session_id=request.session_id,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")


@app.post("/sessions/{session_id}/end")
async def end_session(session_id: str, agent: RestaurantAgent = Depends(get_agent)):
    """End a conversation session"""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # End agent session if active
    if agent.current_session_id == session_id:
        farewell = agent.end_session()
    else:
        farewell = "Session ended. Thank you!"
    
    # Remove from active sessions
    del active_sessions[session_id]
    
    return {
        "success": True,
        "message": farewell,
        "session_id": session_id
    }


@app.get("/sessions", response_model=Dict[str, Any])
async def list_sessions():
    """List all active sessions"""
    sessions = []
    for session_id, customer_id in active_sessions.items():
        customer = customer_db.get_customer(customer_id)
        sessions.append({
            "session_id": session_id,
            "customer_id": customer_id,
            "customer_name": customer.name if customer else "Unknown"
        })
    
    return {
        "success": True,
        "count": len(sessions),
        "sessions": sessions
    }


# Statistics endpoint
@app.get("/stats", response_model=Dict[str, Any])
async def get_stats():
    """Get system statistics"""
    customers = customer_db.get_all_customers()
    total_orders = sum(c.total_orders for c in customers)
    total_revenue = sum(c.total_spent for c in customers)
    
    return {
        "total_customers": len(customers),
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "active_sessions": len(active_sessions),
        "menu_items": len(restaurant_menu.get_all_items())
    }


if __name__ == "__main__":
    import uvicorn
    
    # Run the API server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
