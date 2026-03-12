"""
Restaurant Menu Module
Manages menu items, ingredients, pricing, and dietary information.
"""

from typing import List, Dict, Optional
from enum import Enum
from pydantic import BaseModel


class DietaryCategory(str, Enum):
    """Dietary categories for menu items"""
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    GLUTEN_FREE = "gluten_free"
    DAIRY_FREE = "dairy_free"
    NUT_FREE = "nut_free"
    HALAL = "halal"
    KOSHER = "kosher"


class MenuItem(BaseModel):
    """Menu item with complete nutritional and allergen information"""
    id: str
    name: str
    description: str
    price: float
    category: str
    ingredients: List[str]
    allergens: List[str]
    dietary_tags: List[DietaryCategory]
    calories: int
    preparation_time: int  # in minutes
    available: bool = True


class RestaurantMenu:
    """Restaurant menu manager with allergen checking capabilities"""
    
    def __init__(self):
        self.menu_items = self._initialize_menu()
        self.categories = self._get_categories()
    
    def _initialize_menu(self) -> Dict[str, MenuItem]:
        """Initialize the restaurant menu with sample items"""
        items = [
            # Appetizers
            MenuItem(
                id="app_001",
                name="Bruschetta",
                description="Grilled bread with tomatoes, garlic, and fresh basil",
                price=8.99,
                category="Appetizer",
                ingredients=["bread", "tomatoes", "garlic", "basil", "olive oil", "balsamic vinegar"],
                allergens=["gluten", "garlic"],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.VEGAN, DietaryCategory.DAIRY_FREE],
                calories=150,
                preparation_time=10
            ),
            MenuItem(
                id="app_002",
                name="Mozzarella Sticks",
                description="Crispy fried mozzarella with marinara sauce",
                price=9.99,
                category="Appetizer",
                ingredients=["mozzarella cheese", "bread crumbs", "eggs", "flour", "marinara sauce"],
                allergens=["dairy", "gluten", "eggs"],
                dietary_tags=[DietaryCategory.VEGETARIAN],
                calories=320,
                preparation_time=15
            ),
            MenuItem(
                id="app_003",
                name="Spring Rolls",
                description="Crispy vegetable spring rolls with sweet chili sauce",
                price=7.99,
                category="Appetizer",
                ingredients=["cabbage", "carrots", "mushrooms", "rice paper", "soy sauce", "ginger"],
                allergens=["soy", "gluten"],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.VEGAN, DietaryCategory.DAIRY_FREE],
                calories=180,
                preparation_time=12
            ),
            
            # Main Courses
            MenuItem(
                id="main_001",
                name="Margherita Pizza",
                description="Classic pizza with tomato sauce, mozzarella, and fresh basil",
                price=14.99,
                category="Main Course",
                ingredients=["pizza dough", "tomato sauce", "mozzarella cheese", "basil", "olive oil"],
                allergens=["gluten", "dairy"],
                dietary_tags=[DietaryCategory.VEGETARIAN],
                calories=850,
                preparation_time=20
            ),
            MenuItem(
                id="main_002",
                name="Grilled Salmon",
                description="Atlantic salmon with lemon butter sauce and seasonal vegetables",
                price=22.99,
                category="Main Course",
                ingredients=["salmon", "butter", "lemon", "asparagus", "carrots", "herbs"],
                allergens=["fish", "dairy"],
                dietary_tags=[DietaryCategory.GLUTEN_FREE, DietaryCategory.NUT_FREE],
                calories=450,
                preparation_time=25
            ),
            MenuItem(
                id="main_003",
                name="Chicken Alfredo Pasta",
                description="Creamy fettuccine with grilled chicken and parmesan",
                price=17.99,
                category="Main Course",
                ingredients=["fettuccine pasta", "chicken breast", "heavy cream", "parmesan cheese", "garlic", "butter"],
                allergens=["gluten", "dairy", "garlic"],
                dietary_tags=[DietaryCategory.NUT_FREE],
                calories=920,
                preparation_time=22
            ),
            MenuItem(
                id="main_004",
                name="Vegetable Stir Fry",
                description="Mixed vegetables with tofu in savory sauce over rice",
                price=13.99,
                category="Main Course",
                ingredients=["tofu", "broccoli", "bell peppers", "carrots", "soy sauce", "ginger", "garlic", "rice"],
                allergens=["soy", "garlic"],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.VEGAN, DietaryCategory.DAIRY_FREE, DietaryCategory.GLUTEN_FREE],
                calories=420,
                preparation_time=18
            ),
            MenuItem(
                id="main_005",
                name="Beef Burger",
                description="Angus beef patty with lettuce, tomato, cheese, and fries",
                price=15.99,
                category="Main Course",
                ingredients=["beef patty", "burger bun", "cheddar cheese", "lettuce", "tomato", "pickles", "potatoes", "ketchup"],
                allergens=["gluten", "dairy"],
                dietary_tags=[DietaryCategory.NUT_FREE],
                calories=980,
                preparation_time=20
            ),
            MenuItem(
                id="main_006",
                name="Thai Green Curry",
                description="Spicy green curry with coconut milk, chicken, and vegetables",
                price=16.99,
                category="Main Course",
                ingredients=["chicken", "coconut milk", "green curry paste", "bamboo shoots", "bell peppers", "basil", "rice"],
                allergens=["coconut"],
                dietary_tags=[DietaryCategory.GLUTEN_FREE, DietaryCategory.DAIRY_FREE, DietaryCategory.NUT_FREE],
                calories=520,
                preparation_time=25
            ),
            
            # Salads
            MenuItem(
                id="salad_001",
                name="Caesar Salad",
                description="Romaine lettuce with parmesan, croutons, and Caesar dressing",
                price=11.99,
                category="Salad",
                ingredients=["romaine lettuce", "parmesan cheese", "croutons", "caesar dressing", "garlic", "anchovies", "eggs"],
                allergens=["dairy", "gluten", "fish", "eggs", "garlic"],
                dietary_tags=[DietaryCategory.NUT_FREE],
                calories=350,
                preparation_time=10
            ),
            MenuItem(
                id="salad_002",
                name="Greek Salad",
                description="Fresh vegetables with feta cheese and olives",
                price=10.99,
                category="Salad",
                ingredients=["cucumber", "tomatoes", "red onion", "feta cheese", "olives", "olive oil", "oregano"],
                allergens=["dairy"],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.GLUTEN_FREE, DietaryCategory.NUT_FREE],
                calories=280,
                preparation_time=8
            ),
            
            # Desserts
            MenuItem(
                id="dessert_001",
                name="Chocolate Lava Cake",
                description="Warm chocolate cake with molten center, served with vanilla ice cream",
                price=8.99,
                category="Dessert",
                ingredients=["chocolate", "flour", "eggs", "butter", "sugar", "vanilla ice cream", "milk"],
                allergens=["gluten", "dairy", "eggs"],
                dietary_tags=[DietaryCategory.VEGETARIAN],
                calories=520,
                preparation_time=15
            ),
            MenuItem(
                id="dessert_002",
                name="Tiramisu",
                description="Classic Italian dessert with coffee-soaked ladyfingers",
                price=9.99,
                category="Dessert",
                ingredients=["ladyfinger cookies", "mascarpone cheese", "eggs", "coffee", "cocoa powder", "sugar"],
                allergens=["gluten", "dairy", "eggs"],
                dietary_tags=[DietaryCategory.VEGETARIAN],
                calories=450,
                preparation_time=20
            ),
            MenuItem(
                id="dessert_003",
                name="Fresh Fruit Sorbet",
                description="Dairy-free fruit sorbet, choice of mango, raspberry, or lemon",
                price=6.99,
                category="Dessert",
                ingredients=["fruit puree", "sugar", "water", "lemon juice"],
                allergens=[],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.VEGAN, DietaryCategory.DAIRY_FREE, DietaryCategory.GLUTEN_FREE, DietaryCategory.NUT_FREE],
                calories=180,
                preparation_time=5
            ),
            
            # Beverages
            MenuItem(
                id="bev_001",
                name="Fresh Lemonade",
                description="Freshly squeezed lemonade",
                price=3.99,
                category="Beverage",
                ingredients=["lemon juice", "water", "sugar", "ice"],
                allergens=[],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.VEGAN, DietaryCategory.GLUTEN_FREE, DietaryCategory.DAIRY_FREE, DietaryCategory.NUT_FREE],
                calories=120,
                preparation_time=5
            ),
            MenuItem(
                id="bev_002",
                name="Mango Lassi",
                description="Traditional Indian yogurt drink with mango",
                price=4.99,
                category="Beverage",
                ingredients=["mango", "yogurt", "milk", "sugar", "cardamom"],
                allergens=["dairy"],
                dietary_tags=[DietaryCategory.VEGETARIAN, DietaryCategory.GLUTEN_FREE, DietaryCategory.NUT_FREE],
                calories=180,
                preparation_time=5
            ),
        ]
        
        return {item.id: item for item in items}
    
    def _get_categories(self) -> List[str]:
        """Get all unique menu categories"""
        return list(set(item.category for item in self.menu_items.values()))
    
    def get_all_items(self) -> List[MenuItem]:
        """Get all menu items"""
        return list(self.menu_items.values())
    
    def get_item_by_id(self, item_id: str) -> Optional[MenuItem]:
        """Get menu item by ID"""
        return self.menu_items.get(item_id)
    
    def get_item_by_name(self, name: str) -> Optional[MenuItem]:
        """Get menu item by name (case-insensitive)"""
        name_lower = name.lower()
        for item in self.menu_items.values():
            if item.name.lower() == name_lower:
                return item
        return None
    
    def get_items_by_category(self, category: str) -> List[MenuItem]:
        """Get all items in a category"""
        return [item for item in self.menu_items.values() if item.category == category]
    
    def check_allergens(self, item_id: str, customer_allergens: List[str]) -> Dict[str, any]:
        """
        Check if menu item contains any customer allergens
        Returns dict with safe status and details
        """
        item = self.get_item_by_id(item_id)
        if not item:
            return {"safe": False, "reason": "Item not found", "conflicts": []}
        
        conflicts = [allergen for allergen in customer_allergens if allergen in item.allergens]
        
        return {
            "safe": len(conflicts) == 0,
            "item_name": item.name,
            "allergens_in_dish": item.allergens,
            "conflicts": conflicts,
            "reason": f"Contains {', '.join(conflicts)}" if conflicts else "Safe to eat"
        }
    
    def find_safe_alternatives(self, customer_allergens: List[str], category: Optional[str] = None) -> List[MenuItem]:
        """Find menu items safe for customer's allergies"""
        safe_items = []
        items = self.get_items_by_category(category) if category else self.get_all_items()
        
        for item in items:
            if not any(allergen in item.allergens for allergen in customer_allergens):
                safe_items.append(item)
        
        return safe_items
    
    def get_items_by_dietary_preference(self, dietary_tags: List[DietaryCategory]) -> List[MenuItem]:
        """Get items matching dietary preferences"""
        matching_items = []
        for item in self.menu_items.values():
            if all(tag in item.dietary_tags for tag in dietary_tags):
                matching_items.append(item)
        return matching_items
    
    def search_menu(self, query: str) -> List[MenuItem]:
        """Search menu by name or description"""
        query_lower = query.lower()
        results = []
        for item in self.menu_items.values():
            if (query_lower in item.name.lower() or 
                query_lower in item.description.lower() or
                any(query_lower in ingredient.lower() for ingredient in item.ingredients)):
                results.append(item)
        return results
    
    def get_menu_summary(self) -> str:
        """Get a formatted menu summary for the AI agent"""
        summary = "🍽️  RESTAURANT MENU\n\n"
        
        for category in self.categories:
            summary += f"\n{'='*50}\n{category.upper()}\n{'='*50}\n\n"
            items = self.get_items_by_category(category)
            
            for item in items:
                summary += f"📍 {item.name} - ${item.price}\n"
                summary += f"   {item.description}\n"
                summary += f"   Ingredients: {', '.join(item.ingredients)}\n"
                if item.allergens:
                    summary += f"   ⚠️  Allergens: {', '.join(item.allergens)}\n"
                if item.dietary_tags:
                    summary += f"   🥗 Dietary: {', '.join([tag.value for tag in item.dietary_tags])}\n"
                summary += f"   ⏱️  Prep time: {item.preparation_time} min | 🔥 Calories: {item.calories}\n\n"
        
        return summary


# Global menu instance
restaurant_menu = RestaurantMenu()


if __name__ == "__main__":
    # Demo the menu system
    menu = RestaurantMenu()
    
    print("Menu Categories:", menu.categories)
    print("\n" + "="*50)
    print(menu.get_menu_summary())
    
    # Test allergen checking
    print("\n" + "="*50)
    print("Testing allergen check for dairy-allergic customer:")
    result = menu.check_allergens("main_001", ["dairy"])
    print(f"Margherita Pizza: {result}")
    
    # Find safe alternatives
    print("\n" + "="*50)
    print("Safe items for dairy and gluten allergies:")
    safe_items = menu.find_safe_alternatives(["dairy", "gluten"])
    for item in safe_items:
        print(f"  - {item.name}: {item.description}")
