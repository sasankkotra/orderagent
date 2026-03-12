"""
Memory Module
LangChain memory integration with vector database for conversational context
and semantic search of customer preferences and order history.
"""

import os
from typing import List, Dict, Optional
from datetime import datetime

# LangChain 1.2+ compatible imports
from langchain_community.vectorstores import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI

from customer_db import CustomerDatabase, CustomerProfile


class RestaurantMemoryManager:
    """
    Manages both short-term conversation memory and long-term customer memory
    using LangChain and vector databases.
    """
    
    def __init__(
        self,
        customer_db: CustomerDatabase,
        persist_directory: str = "./data/chroma_db",
        use_summary: bool = False
    ):
        self.customer_db = customer_db
        self.persist_directory = persist_directory
        
        # Initialize embeddings with fallback
        try:
            self.embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")
            # Initialize vector store for semantic search
            self.vector_store = self._initialize_vector_store()
        except Exception as e:
            print(f"⚠️  Warning: Vector embeddings unavailable ({str(e)[:100]})")
            print("   Agent will work without semantic search features.")
            self.embeddings = None
            self.vector_store = None
        
        # Conversation memory per session (simplified - just store message lists)
        self.conversation_memories: Dict[str, List] = {}
        
        # LLM for summary memory (if needed)
        self.llm = ChatGoogleGenerativeAI(temperature=0, model="gemini-2.5-flash")
    
    def _initialize_vector_store(self) -> Chroma:
        """Initialize or load Chroma vector store"""
        try:
            # Try to load existing vector store
            vector_store = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings,
                collection_name="customer_interactions"
            )
            return vector_store
        except Exception as e:
            print(f"Creating new vector store: {e}")
            # Create new vector store if none exists
            vector_store = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings,
                collection_name="customer_interactions"
            )
            return vector_store
    
    def get_conversation_memory(self, session_id: str) -> List:
        """Get or create conversation memory for a session"""
        if session_id not in self.conversation_memories:
            self.conversation_memories[session_id] = []
        return self.conversation_memories[session_id]
    
    def clear_conversation_memory(self, session_id: str):
        """Clear conversation memory for a session"""
        if session_id in self.conversation_memories:
            self.conversation_memories[session_id] = []
    
    def store_interaction(
        self,
        customer_id: str,
        interaction_type: str,
        content: str,
        metadata: Optional[Dict] = None
    ):
        """
        Store customer interaction in vector database for semantic search
        
        Args:
            customer_id: Customer identifier
            interaction_type: Type of interaction (order, preference, complaint, etc.)
            content: Interaction content
            metadata: Additional metadata
        """
        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            print(f"Customer {customer_id} not found")
            return
        
        # Create document with rich metadata
        doc_metadata = {
            "customer_id": customer_id,
            "customer_name": customer.name,
            "interaction_type": interaction_type,
            "timestamp": datetime.now().isoformat(),
            **(metadata or {})
        }
        
        document = Document(
            page_content=content,
            metadata=doc_metadata
        )
        
        # Add to vector store
        if self.vector_store:
            self.vector_store.add_documents([document])
    
    def search_customer_history(
        self,
        customer_id: str,
        query: str,
        k: int = 5
    ) -> List[Document]:
        """
        Semantic search of customer's interaction history
        
        Args:
            customer_id: Customer identifier
            query: Search query
            k: Number of results to return
        
        Returns:
            List of relevant documents
        """
        if not self.vector_store:
            return []  # Return empty list if vector store unavailable
        
        # Search with customer filter
        results = self.vector_store.similarity_search(
            query,
            k=k,
            filter={"customer_id": customer_id}
        )
        return results
    
    def search_all_interactions(
        self,
        query: str,
        interaction_type: Optional[str] = None,
        k: int = 5
    ) -> List[Document]:
        """
        Search across all customer interactions
        
        Args:
            query: Search query
            interaction_type: Optional filter by interaction type
            k: Number of results
        
        Returns:
            List of relevant documents
        """
        if not self.vector_store:
            return []  # Return empty list if vector store unavailable
        
        filter_dict = {"interaction_type": interaction_type} if interaction_type else None
        results = self.vector_store.similarity_search(
            query,
            k=k,
            filter=filter_dict
        )
        return results
    
    def get_customer_context(self, customer_id: str) -> str:
        """
        Generate comprehensive context about customer for AI agent
        
        Args:
            customer_id: Customer identifier
        
        Returns:
            Formatted string with customer context
        """
        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            return "New customer - no history available"
        
        # Get customer profile summary
        context = self.customer_db.get_customer_summary(customer_id)
        
        # Add recent interactions from vector store
        recent_interactions = self.search_customer_history(
            customer_id,
            query="recent orders preferences",
            k=5
        )
        
        if recent_interactions:
            context += "\n📱 Recent Interactions:\n"
            for doc in recent_interactions:
                interaction_type = doc.metadata.get("interaction_type", "general")
                timestamp = doc.metadata.get("timestamp", "unknown")
                context += f"   [{interaction_type}] {timestamp}: {doc.page_content[:100]}...\n"
        
        return context
    
    def build_recommendation_context(
        self,
        customer_id: str,
        query: str = "favorite dishes preferences"
    ) -> str:
        """
        Build context for personalized recommendations
        
        Args:
            customer_id: Customer identifier
            query: Query to find relevant preferences
        
        Returns:
            Context string for recommendations
        """
        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            return "No customer data available for recommendations"
        
        context = f"Customer: {customer.name}\n"
        context += f"Allergens to AVOID: {', '.join(customer.allergens) if customer.allergens else 'None'}\n"
        
        if customer.preferences.dietary_restrictions:
            context += f"Dietary Restrictions: {', '.join(customer.preferences.dietary_restrictions)}\n"
        
        if customer.preferences.favorite_dishes:
            context += f"Favorite Dishes: {', '.join(customer.preferences.favorite_dishes)}\n"
        
        # Get order patterns from history
        if customer.order_history:
            recent_orders = customer.order_history[-5:]
            ordered_items = []
            for order in recent_orders:
                for item in order.items:
                    ordered_items.append(item.item_name)
            
            if ordered_items:
                context += f"Recently Ordered: {', '.join(set(ordered_items))}\n"
        
        return context
    
    def store_order_interaction(self, customer_id: str, order_items: List[str], total: float):
        """Store order as an interaction"""
        content = f"Customer ordered: {', '.join(order_items)}. Total: ${total:.2f}"
        self.store_interaction(
            customer_id=customer_id,
            interaction_type="order",
            content=content,
            metadata={"total_amount": total, "items_count": len(order_items)}
        )
    
    def store_preference_interaction(self, customer_id: str, preference: str):
        """Store customer preference as an interaction"""
        self.store_interaction(
            customer_id=customer_id,
            interaction_type="preference",
            content=preference
        )
    
    def store_allergy_interaction(self, customer_id: str, allergen: str):
        """Store allergen information as an interaction"""
        content = f"Customer has allergy to: {allergen}"
        self.store_interaction(
            customer_id=customer_id,
            interaction_type="allergy",
            content=content,
            metadata={"allergen": allergen}
        )


def create_memory_manager(customer_db: CustomerDatabase) -> RestaurantMemoryManager:
    """Factory function to create memory manager"""
    persist_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma_db")
    return RestaurantMemoryManager(
        customer_db=customer_db,
        persist_directory=persist_dir
    )


if __name__ == "__main__":
    # Demo the memory system
    from customer_db import CustomerDatabase
    
    # Initialize
    customer_db = CustomerDatabase("./data/test_customers.json")
    memory_manager = RestaurantMemoryManager(customer_db)
    
    # Create test customer if not exists
    try:
        customer = customer_db.create_customer(
            customer_id="test_001",
            name="Test Customer",
            allergens=["dairy"]
        )
    except ValueError:
        customer = customer_db.get_customer("test_001")
    
    # Store interactions
    print("Storing interactions...")
    memory_manager.store_interaction(
        customer_id="test_001",
        interaction_type="order",
        content="Ordered Margherita Pizza and Fresh Lemonade"
    )
    
    memory_manager.store_preference_interaction(
        customer_id="test_001",
        preference="Loves spicy food and vegetarian options"
    )
    
    # Get conversation memory
    session_memory = memory_manager.get_conversation_memory("session_001")
    print(f"Session memory created: {session_memory.memory_key}")
    
    # Get customer context
    print("\n" + "="*60)
    print("Customer Context for AI Agent:")
    print("="*60)
    context = memory_manager.get_customer_context("test_001")
    print(context)
    
    # Search interactions
    print("\n" + "="*60)
    print("Searching for 'pizza' in customer history:")
    print("="*60)
    results = memory_manager.search_customer_history("test_001", "pizza", k=3)
    for i, doc in enumerate(results, 1):
        print(f"{i}. {doc.page_content}")
        print(f"   Metadata: {doc.metadata}\n")
