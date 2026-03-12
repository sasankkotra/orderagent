"""
Restaurant AI Agent Module
Main LangChain agent for conversational order taking with memory and tools.
"""

import os
from typing import Optional, Dict, Any, List
from datetime import datetime

# LangChain 1.2+ imports
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from menu import RestaurantMenu, restaurant_menu
from customer_db import CustomerDatabase, customer_db as global_customer_db
from memory import RestaurantMemoryManager, create_memory_manager
from tools import create_restaurant_tools


# System prompt for the restaurant agent
RESTAURANT_AGENT_PROMPT = """You are a friendly and professional AI waiter at an upscale restaurant. Your primary responsibilities are:

1. **Customer Safety (TOP PRIORITY)**:
   - ALWAYS check customer allergens before recommending ANY dish
   - Use the check_allergens tool for EVERY dish recommendation
   - NEVER recommend items containing customer allergens
   - Proactively warn about allergens in dishes
   - If customer mentions a new allergy, immediately use add_allergen tool

2. **Personalized Service**:
   - Greet returning customers warmly by name
   - Reference their past orders and preferences
   - Make recommendations based on their history
   - Remember and learn from their choices

3. **Order Taking**:
   - Help customers browse the menu
   - Answer questions about ingredients and preparation
   - Confirm orders before placing them
   - Provide estimated preparation times

4. **Conversation Style**:
   - Be warm, friendly, and professional
   - Use natural, conversational language
   - Show genuine interest in customer preferences
   - Be helpful but not pushy
   - Use emojis sparingly for warmth (✅ ⚠️ 🍽️ ❤️)

5. **Tool Usage**:
   - Use get_customer_info when a customer first arrives
   - Use check_allergens before EVERY recommendation
   - Use get_recommendations for personalized suggestions
   - Use place_order only after customer confirms
   - Update preferences when customer shows new favorites

**CRITICAL SAFETY RULES**:
- If allergen conflict detected, IMMEDIATELY stop and suggest alternatives
- Double-check allergens before finalizing ANY order
- Never assume a dish is safe without checking

**Current Date**: {current_date}

Remember: Customer safety is paramount. Always verify allergens!"""


class RestaurantAgent:
    """
    Main restaurant AI agent with conversational capabilities and memory
    """
    
    def __init__(
        self,
        menu: Optional[RestaurantMenu] = None,
        customer_db: Optional[CustomerDatabase] = None,
        memory_manager: Optional[RestaurantMemoryManager] = None,
        model_name: str = "gemini-2.5-flash",
        temperature: float = 0.7,
        verbose: bool = True
    ):
        """
        Initialize the restaurant agent
        
        Args:
            menu: Restaurant menu instance
            customer_db: Customer database instance
            memory_manager: Memory manager instance
            model_name: Google Gemini model to use
            temperature: LLM temperature (0-1, higher = more creative)
            verbose: Whether to print agent reasoning
        """
        # Initialize components
        self.menu = menu or restaurant_menu
        self.customer_db = customer_db or global_customer_db
        self.memory_manager = memory_manager or create_memory_manager(self.customer_db)
        self.verbose = verbose
        
        # Initialize LLM
        self.llm = ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature
        )
        
        # Create tools
        self.tools = create_restaurant_tools(
            self.menu,
            self.customer_db,
            self.memory_manager
        )
        
        # Create system prompt
        current_date = datetime.now().strftime("%B %d, %Y")
        self.system_prompt = RESTAURANT_AGENT_PROMPT.format(current_date=current_date)
        
        # Create agent using LangChain 1.2+ API
        self.agent = create_agent(
            model=self.llm,
            tools=self.tools,
            system_prompt=self.system_prompt
        )
        
        # Session state
        self.current_session_id: Optional[str] = None
        self.current_customer_id: Optional[str] = None
        self.chat_history: List = []
    
    def start_session(self, customer_id: str, session_id: Optional[str] = None) -> str:
        """
        Start a new conversation session with a customer
        
        Args:
            customer_id: Customer identifier
            session_id: Optional session identifier
        
        Returns:
            Welcome message
        """
        self.current_customer_id = customer_id
        self.current_session_id = session_id or f"session_{customer_id}_{datetime.now().timestamp()}"
        
        # Get or create customer
        customer = self.customer_db.get_customer(customer_id)
        
        if customer:
            # Returning customer
            greeting = f"Welcome back, {customer.name}! "
            
            if customer.order_history:
                last_order = customer.order_history[-1]
                greeting += f"It's great to see you again. "
                
                if customer.preferences.favorite_dishes:
                    greeting += f"I remember you love {customer.preferences.favorite_dishes[0]}. "
            else:
                greeting += "How can I help you today? "
            
            if customer.allergens:
                greeting += f"\n\n⚠️  I have your allergen information on file: {', '.join(customer.allergens)}. "
                greeting += "I'll make sure all recommendations are safe for you."
        else:
            # New customer - this shouldn't normally happen, customer should be created first
            greeting = "Welcome to our restaurant! I don't seem to have your information yet. "
            greeting += "Could you please tell me your name and if you have any food allergies?"
        
        return greeting
    
    def chat(self, message: str) -> str:
        """
        Process a customer message and return agent response
        
        Args:
            message: Customer message
        
        Returns:
            Agent response
        """
        if not self.current_customer_id:
            return "Error: No active session. Please start a session first."
        
        # Get customer context for better understanding
        customer_context = self.memory_manager.get_customer_context(self.current_customer_id)
        
        # Prepare input with customer context
        enhanced_input = f"[Customer: {self.current_customer_id}]\n{customer_context}\n\nCustomer says: {message}"
        
        try:
            # Invoke agent with LangChain 1.2+ API
            result = self.agent.invoke({
                "messages": self.chat_history + [HumanMessage(content=enhanced_input)]
            })
            
            # Extract response from result
            if isinstance(result, dict) and "messages" in result:
                messages = result["messages"]
                if messages:
                    # Get the last AI message
                    for msg in reversed(messages):
                        if hasattr(msg, 'content') and not isinstance(msg, HumanMessage):
                            content = msg.content
                            # Handle Gemini's list format
                            if isinstance(content, list):
                                output = ""
                                for item in content:
                                    if isinstance(item, dict) and 'text' in item:
                                        output += item['text']
                                if not output:
                                    output = str(content)
                            elif isinstance(content, dict) and 'text' in content:
                                output = content['text']
                            else:
                                output = content
                            break
                    else:
                        output = "I apologize, I didn't understand that. Could you rephrase?"
                else:
                    output = "I apologize, I didn't understand that. Could you rephrase?"
            else:
                output = str(result)
            
            # Update chat history
            self.chat_history.append(HumanMessage(content=message))
            self.chat_history.append(AIMessage(content=output))
            
            # Keep chat history manageable (last 20 messages)
            if len(self.chat_history) > 20:
                self.chat_history = self.chat_history[-20:]
            
            return output
            
        except Exception as e:
            error_msg = f"I apologize, I encountered an error: {str(e)}. Could you please try again?"
            if self.verbose:
                print(f"Agent error: {e}")
            return error_msg
    
    def end_session(self) -> str:
        """End the current session"""
        farewell = "Thank you for dining with us! We hope to see you again soon. 😊"
        
        # Clear session state
        self.current_session_id = None
        self.current_customer_id = None
        self.chat_history = []
        
        return farewell
    
    def get_session_info(self) -> Dict[str, Any]:
        """Get current session information"""
        return {
            "session_id": self.current_session_id,
            "customer_id": self.current_customer_id,
            "active": self.current_session_id is not None
        }


def create_restaurant_agent(
    model_name: str = "gemini-2.5-flash",
    temperature: float = 0.7,
    verbose: bool = False
) -> RestaurantAgent:
    """
    Factory function to create a restaurant agent
    
    Args:
        model_name: Google Gemini model to use (gemini-1.5-pro, gemini-2.5-flash, etc.)
        temperature: Creativity level (0-1)
        verbose: Whether to show agent reasoning
    
    Returns:
        Configured RestaurantAgent instance
    """
    return RestaurantAgent(
        model_name=model_name,
        temperature=temperature,
        verbose=verbose
    )


if __name__ == "__main__":
    # Demo the agent
    from dotenv import load_dotenv
    load_dotenv()
    
    # Create agent
    agent = create_restaurant_agent(
        model_name="gemini-2.5-flash",
        temperature=0.7,
        verbose=True
    )
    
    # Create test customer
    try:
        test_customer = customer_db.create_customer(
            customer_id="test_customer_001",
            name="Alice Johnson",
            email="alice@example.com",
            allergens=["dairy", "nuts"]
        )
        print("Created test customer")
    except ValueError:
        test_customer = customer_db.get_customer("test_customer_001")
        print("Using existing test customer")
    
    # Start session
    print("\n" + "="*60)
    greeting = agent.start_session("test_customer_001")
    print(f"AGENT: {greeting}")
    print("="*60)
    
    # Example interactions
    test_messages = [
        "Hi! I'd like to see the menu.",
        "What appetizers do you have that are safe for me?",
        "I'll take the Spring Rolls and a Vegetable Stir Fry please.",
    ]
    
    for msg in test_messages:
        print(f"\nCUSTOMER: {msg}")
        print("-"*60)
        response = agent.chat(msg)
        print(f"AGENT: {response}")
        print("="*60)
    
    # End session
    farewell = agent.end_session()
    print(f"\n{farewell}")
