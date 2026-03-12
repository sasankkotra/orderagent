"""
LangChain Tools Module
Defines tools that the AI agent can use to interact with the restaurant system.
"""

from typing import List, Optional
from datetime import datetime
from langchain_core.tools import tool

# Use pydantic directly for newer versions
try:
    from langchain_core.pydantic_v1 import BaseModel, Field
except ImportError:
    try:
        from langchain.pydantic_v1 import BaseModel, Field
    except ImportError:
        from pydantic import BaseModel, Field

from menu import RestaurantMenu
from customer_db import CustomerDatabase, OrderItem
from memory import RestaurantMemoryManager


class MenuSearchInput(BaseModel):
    """Input for menu search tool"""
    query: str = Field(description="Search query for menu items (name, ingredient, or description)")


class AllergenCheckInput(BaseModel):
    """Input for allergen check tool"""
    item_name: str = Field(description="Name of the menu item to check")
    customer_id: str = Field(description="Customer ID to check allergens for")


class RecommendationInput(BaseModel):
    """Input for recommendation tool"""
    customer_id: str = Field(description="Customer ID to get recommendations for")
    category: Optional[str] = Field(None, description="Optional menu category to filter by")


class OrderPlacementInput(BaseModel):
    """Input for order placement tool"""
    customer_id: str = Field(description="Customer ID placing the order")
    item_names: List[str] = Field(description="List of menu item names to order")
    notes: Optional[str] = Field(None, description="Optional order notes")


class CustomerInfoInput(BaseModel):
    """Input for customer info tool"""
    customer_id: str = Field(description="Customer ID to retrieve information for")


class UpdatePreferenceInput(BaseModel):
    """Input for updating customer preferences"""
    customer_id: str = Field(description="Customer ID")
    preference_type: str = Field(description="Type: 'favorite', 'dietary', 'spice_level'")
    value: str = Field(description="The preference value to add/update")


def create_restaurant_tools(
    menu: RestaurantMenu,
    customer_db: CustomerDatabase,
    memory_manager: RestaurantMemoryManager
) -> List:
    """
    Create all LangChain tools for the restaurant agent
    
    Args:
        menu: Restaurant menu instance
        customer_db: Customer database instance
        memory_manager: Memory manager instance
    
    Returns:
        List of LangChain tools
    """
    
    @tool("search_menu", args_schema=MenuSearchInput)
    def search_menu(query: str) -> str:
        """
        Search the restaurant menu by name, ingredient, or description.
        Use this to find menu items based on customer requests.
        """
        results = menu.search_menu(query)
        if not results:
            return f"No menu items found matching '{query}'"
        
        response = f"Found {len(results)} items matching '{query}':\n\n"
        for item in results:
            response += f"📍 {item.name} - ${item.price}\n"
            response += f"   {item.description}\n"
            response += f"   Ingredients: {', '.join(item.ingredients)}\n"
            if item.allergens:
                response += f"   ⚠️  Contains: {', '.join(item.allergens)}\n"
            response += "\n"
        
        return response
    
    @tool("check_allergens", args_schema=AllergenCheckInput)
    def check_allergens(item_name: str, customer_id: str) -> str:
        """
        Check if a menu item is safe for a customer based on their allergens.
        CRITICAL: Always use this before recommending or confirming any dish!
        """
        customer = customer_db.get_customer(customer_id)
        if not customer:
            return f"Customer {customer_id} not found"
        
        # Find the menu item
        item = menu.get_item_by_name(item_name)
        if not item:
            return f"Menu item '{item_name}' not found"
        
        # Check allergens
        result = menu.check_allergens(item.id, customer.allergens)
        
        if result["safe"]:
            return f"✅ {item.name} is SAFE for {customer.name} (no allergen conflicts)"
        else:
            conflicts = result["conflicts"]
            return f"⚠️  DANGER! {item.name} contains {', '.join(conflicts)} which {customer.name} is allergic to! DO NOT RECOMMEND THIS ITEM!"
    
    @tool("get_customer_info", args_schema=CustomerInfoInput)
    def get_customer_info(customer_id: str) -> str:
        """
        Get complete customer profile including allergies, preferences, and order history.
        Use this when a customer arrives to personalize their experience.
        """
        return memory_manager.get_customer_context(customer_id)
    
    @tool("get_recommendations", args_schema=RecommendationInput)
    def get_recommendations(customer_id: str, category: Optional[str] = None) -> str:
        """
        Get personalized dish recommendations based on customer preferences and safe allergens.
        This tool automatically filters out items with allergens.
        """
        customer = customer_db.get_customer(customer_id)
        if not customer:
            return f"Customer {customer_id} not found"
        
        # Get safe items (no allergen conflicts)
        safe_items = menu.find_safe_alternatives(customer.allergens, category)
        
        if not safe_items:
            return f"No safe items found in category '{category}'" if category else "No safe items found"
        
        # Build recommendation based on preferences
        recommendations = []
        
        # Prioritize favorites
        for item in safe_items:
            if item.name in customer.preferences.favorite_dishes:
                recommendations.append((item, "⭐ Favorite"))
        
        # Add items matching dietary restrictions
        if customer.preferences.dietary_restrictions:
            for item in safe_items:
                dietary_tags = [tag.value for tag in item.dietary_tags]
                if any(restriction in dietary_tags for restriction in customer.preferences.dietary_restrictions):
                    if (item, "⭐ Favorite") not in recommendations:
                        recommendations.append((item, "🥗 Matches dietary preference"))
        
        # Add other safe items
        for item in safe_items[:5]:  # Limit to 5 additional items
            if not any(item == rec[0] for rec in recommendations):
                recommendations.append((item, "✅ Safe option"))
        
        # Format response
        response = f"Personalized recommendations for {customer.name}:\n"
        if customer.allergens:
            response += f"⚠️  (Filtered out items with: {', '.join(customer.allergens)})\n\n"
        
        for i, (item, reason) in enumerate(recommendations[:8], 1):
            response += f"{i}. {reason} {item.name} - ${item.price}\n"
            response += f"   {item.description}\n\n"
        
        return response
    
    @tool("place_order", args_schema=OrderPlacementInput)
    def place_order(customer_id: str, item_names: List[str], notes: Optional[str] = None) -> str:
        """
        Place an order for a customer. This finalizes the order and saves it to history.
        IMPORTANT: Always confirm the order with the customer before using this tool!
        """
        customer = customer_db.get_customer(customer_id)
        if not customer:
            return f"Customer {customer_id} not found"
        
        # Build order items
        order_items = []
        total_price = 0.0
        
        for item_name in item_names:
            menu_item = menu.get_item_by_name(item_name)
            if not menu_item:
                return f"Error: Menu item '{item_name}' not found. Order cancelled."
            
            # Final allergen check
            allergen_check = menu.check_allergens(menu_item.id, customer.allergens)
            if not allergen_check["safe"]:
                return f"⚠️  CRITICAL ERROR: {item_name} contains allergens {allergen_check['conflicts']}! Order CANCELLED for safety!"
            
            order_item = OrderItem(
                item_id=menu_item.id,
                item_name=menu_item.name,
                quantity=1,
                price=menu_item.price,
                timestamp=datetime.now().isoformat()
            )
            order_items.append(order_item)
            total_price += menu_item.price
        
        # Generate order ID
        order_id = f"ORD_{customer_id}_{len(customer.order_history) + 1}"
        
        # Save order
        success = customer_db.add_order(
            customer_id=customer_id,
            order_id=order_id,
            items=order_items,
            total_price=total_price,
            notes=notes
        )
        
        if success:
            # Store in memory
            memory_manager.store_order_interaction(
                customer_id=customer_id,
                order_items=item_names,
                total=total_price
            )
            
            # Format confirmation
            response = f"✅ Order confirmed for {customer.name}!\n\n"
            response += f"Order ID: {order_id}\n"
            response += "Items:\n"
            for item in order_items:
                response += f"  • {item.item_name} - ${item.price}\n"
            response += f"\nTotal: ${total_price:.2f}\n"
            if notes:
                response += f"Notes: {notes}\n"
            response += f"\nEstimated preparation time: {sum(menu.get_item_by_name(name).preparation_time for name in item_names)} minutes"
            
            return response
        else:
            return "Error: Failed to place order. Please try again."
    
    @tool("get_full_menu")
    def get_full_menu() -> str:
        """
        Get the complete restaurant menu with all items, prices, and ingredients.
        Use this when customer asks to see the full menu or browse options.
        """
        return menu.get_menu_summary()
    
    @tool("get_menu_by_category")
    def get_menu_by_category(category: str) -> str:
        """
        Get all menu items in a specific category (Appetizer, Main Course, Salad, Dessert, Beverage).
        """
        items = menu.get_items_by_category(category)
        if not items:
            return f"No items found in category '{category}'. Available categories: {', '.join(menu.categories)}"
        
        response = f"{category.upper()} MENU\n{'='*50}\n\n"
        for item in items:
            response += f"📍 {item.name} - ${item.price}\n"
            response += f"   {item.description}\n"
            response += f"   Ingredients: {', '.join(item.ingredients)}\n"
            if item.allergens:
                response += f"   ⚠️  Contains: {', '.join(item.allergens)}\n"
            response += "\n"
        
        return response
    
    @tool("update_customer_preference", args_schema=UpdatePreferenceInput)
    def update_customer_preference(customer_id: str, preference_type: str, value: str) -> str:
        """
        Update customer preferences (favorite dishes, dietary restrictions, spice level).
        Use when customer mentions new preferences or favorites.
        """
        customer = customer_db.get_customer(customer_id)
        if not customer:
            return f"Customer {customer_id} not found"
        
        if preference_type == "favorite":
            if value not in customer.preferences.favorite_dishes:
                customer.preferences.favorite_dishes.append(value)
                memory_manager.store_preference_interaction(customer_id, f"Added favorite: {value}")
                return f"✅ Added '{value}' to {customer.name}'s favorite dishes"
            return f"'{value}' is already in favorites"
        
        elif preference_type == "dietary":
            if value not in customer.preferences.dietary_restrictions:
                customer.preferences.dietary_restrictions.append(value)
                memory_manager.store_preference_interaction(customer_id, f"Added dietary restriction: {value}")
                return f"✅ Added dietary restriction: {value}"
            return f"Dietary restriction '{value}' already exists"
        
        elif preference_type == "spice_level":
            customer.preferences.spice_level = value
            memory_manager.store_preference_interaction(customer_id, f"Set spice level to: {value}")
            return f"✅ Updated spice level to: {value}"
        
        return f"Invalid preference type: {preference_type}"
    
    @tool("add_allergen")
    def add_allergen(customer_id: str, allergen: str) -> str:
        """
        Add a new allergen to customer's profile.
        CRITICAL: Use this immediately when customer mentions any allergy!
        """
        success = customer_db.add_allergen(customer_id, allergen)
        if success:
            memory_manager.store_allergy_interaction(customer_id, allergen)
            return f"⚠️  IMPORTANT: Added '{allergen}' to allergen list for customer {customer_id}. Will avoid in all recommendations."
        return f"Failed to add allergen for customer {customer_id}"
    
    # Return all tools
    return [
        search_menu,
        check_allergens,
        get_customer_info,
        get_recommendations,
        place_order,
        get_full_menu,
        get_menu_by_category,
        update_customer_preference,
        add_allergen
    ]


if __name__ == "__main__":
    # Demo the tools
    from menu import restaurant_menu
    from customer_db import customer_db
    from memory import create_memory_manager
    
    # Create test customer
    try:
        customer = customer_db.create_customer(
            customer_id="demo_001",
            name="Demo Customer",
            allergens=["dairy", "nuts"]
        )
    except ValueError:
        customer = customer_db.get_customer("demo_001")
    
    # Initialize memory manager
    memory_mgr = create_memory_manager(customer_db)
    
    # Create tools
    tools = create_restaurant_tools(restaurant_menu, customer_db, memory_mgr)
    
    print(f"Created {len(tools)} tools for the AI agent:")
    for tool in tools:
        print(f"  • {tool.name}: {tool.description}")
