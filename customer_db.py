"""
Customer Database Module
Manages customer profiles, preferences, allergies, and order history.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from pathlib import Path


class OrderItem(BaseModel):
    """Individual order item"""
    item_id: str
    item_name: str
    quantity: int
    price: float
    timestamp: str


class Order(BaseModel):
    """Customer order record"""
    order_id: str
    customer_id: str
    items: List[OrderItem]
    total_price: float
    timestamp: str
    notes: Optional[str] = None


class CustomerPreferences(BaseModel):
    """Customer dietary preferences and favorite dishes"""
    favorite_dishes: List[str] = Field(default_factory=list)
    preferred_categories: List[str] = Field(default_factory=list)
    disliked_items: List[str] = Field(default_factory=list)
    spice_level: str = "medium"  # mild, medium, hot
    dietary_restrictions: List[str] = Field(default_factory=list)


class CustomerProfile(BaseModel):
    """Complete customer profile"""
    customer_id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    allergens: List[str] = Field(default_factory=list)
    preferences: CustomerPreferences = Field(default_factory=CustomerPreferences)
    order_history: List[Order] = Field(default_factory=list)
    total_orders: int = 0
    total_spent: float = 0.0
    created_at: str
    last_visit: str
    notes: Optional[str] = None


class CustomerDatabase:
    """Customer database manager with persistence"""
    
    def __init__(self, db_path: str = "./data/customers.json"):
        self.db_path = Path(db_path)
        self.customers: Dict[str, CustomerProfile] = {}
        self._ensure_data_directory()
        self._load_database()
    
    def _ensure_data_directory(self):
        """Create data directory if it doesn't exist"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.db_path.exists():
            self._save_database()
    
    def _load_database(self):
        """Load customer database from JSON file"""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    data = json.load(f)
                    self.customers = {
                        customer_id: CustomerProfile(**customer_data)
                        for customer_id, customer_data in data.items()
                    }
            except Exception as e:
                print(f"Error loading database: {e}")
                self.customers = {}
    
    def _save_database(self):
        """Save customer database to JSON file"""
        try:
            with open(self.db_path, 'w') as f:
                data = {
                    customer_id: customer.model_dump()
                    for customer_id, customer in self.customers.items()
                }
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving database: {e}")
    
    def create_customer(
        self,
        customer_id: str,
        name: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        allergens: Optional[List[str]] = None
    ) -> CustomerProfile:
        """Create a new customer profile"""
        if customer_id in self.customers:
            raise ValueError(f"Customer {customer_id} already exists")
        
        now = datetime.now().isoformat()
        customer = CustomerProfile(
            customer_id=customer_id,
            name=name,
            email=email,
            phone=phone,
            allergens=allergens or [],
            created_at=now,
            last_visit=now
        )
        
        self.customers[customer_id] = customer
        self._save_database()
        return customer
    
    def get_customer(self, customer_id: str) -> Optional[CustomerProfile]:
        """Retrieve customer profile by ID"""
        return self.customers.get(customer_id)
    
    def get_customer_by_name(self, name: str) -> Optional[CustomerProfile]:
        """Retrieve customer profile by name (case-insensitive)"""
        name_lower = name.lower()
        for customer in self.customers.values():
            if customer.name.lower() == name_lower:
                return customer
        return None
    
    def update_customer_allergens(self, customer_id: str, allergens: List[str]) -> bool:
        """Update customer's allergen list"""
        customer = self.get_customer(customer_id)
        if not customer:
            return False
        
        customer.allergens = allergens
        self._save_database()
        return True
    
    def add_allergen(self, customer_id: str, allergen: str) -> bool:
        """Add an allergen to customer profile"""
        customer = self.get_customer(customer_id)
        if not customer:
            return False
        
        if allergen not in customer.allergens:
            customer.allergens.append(allergen)
            self._save_database()
        return True
    
    def add_order(
        self,
        customer_id: str,
        order_id: str,
        items: List[OrderItem],
        total_price: float,
        notes: Optional[str] = None
    ) -> bool:
        """Add an order to customer's history"""
        customer = self.get_customer(customer_id)
        if not customer:
            return False
        
        order = Order(
            order_id=order_id,
            customer_id=customer_id,
            items=items,
            total_price=total_price,
            timestamp=datetime.now().isoformat(),
            notes=notes
        )
        
        customer.order_history.append(order)
        customer.total_orders += 1
        customer.total_spent += total_price
        customer.last_visit = order.timestamp
        
        # Update preferences based on order
        self._update_preferences_from_order(customer, items)
        
        self._save_database()
        return True
    
    def _update_preferences_from_order(self, customer: CustomerProfile, items: List[OrderItem]):
        """Automatically update customer preferences based on order patterns"""
        # Track item frequency
        item_frequency = {}
        for order in customer.order_history:
            for item in order.items:
                item_frequency[item.item_name] = item_frequency.get(item.item_name, 0) + 1
        
        # Update favorite dishes (items ordered 3+ times)
        favorites = [item for item, count in item_frequency.items() if count >= 3]
        customer.preferences.favorite_dishes = list(set(favorites))
    
    def update_preferences(
        self,
        customer_id: str,
        favorite_dishes: Optional[List[str]] = None,
        dietary_restrictions: Optional[List[str]] = None,
        spice_level: Optional[str] = None
    ) -> bool:
        """Update customer preferences"""
        customer = self.get_customer(customer_id)
        if not customer:
            return False
        
        if favorite_dishes is not None:
            customer.preferences.favorite_dishes = favorite_dishes
        if dietary_restrictions is not None:
            customer.preferences.dietary_restrictions = dietary_restrictions
        if spice_level is not None:
            customer.preferences.spice_level = spice_level
        
        self._save_database()
        return True
    
    def get_customer_summary(self, customer_id: str) -> str:
        """Get a formatted summary of customer profile for AI agent"""
        customer = self.get_customer(customer_id)
        if not customer:
            return "Customer not found"
        
        summary = f"👤 Customer Profile: {customer.name}\n"
        summary += f"📧 Email: {customer.email or 'N/A'}\n"
        summary += f"📞 Phone: {customer.phone or 'N/A'}\n"
        summary += f"🔢 Customer ID: {customer.customer_id}\n\n"
        
        # Allergens
        if customer.allergens:
            summary += f"⚠️  ALLERGENS: {', '.join(customer.allergens)}\n"
            summary += "⚠️  WARNING: Always check menu items for these allergens!\n\n"
        else:
            summary += "✅ No known allergens\n\n"
        
        # Dietary restrictions
        if customer.preferences.dietary_restrictions:
            summary += f"🥗 Dietary Restrictions: {', '.join(customer.preferences.dietary_restrictions)}\n"
        
        # Preferences
        if customer.preferences.favorite_dishes:
            summary += f"❤️  Favorite Dishes: {', '.join(customer.preferences.favorite_dishes)}\n"
        
        summary += f"🌶️  Spice Level: {customer.preferences.spice_level}\n\n"
        
        # Order history
        summary += f"📊 Order Statistics:\n"
        summary += f"   Total Orders: {customer.total_orders}\n"
        summary += f"   Total Spent: ${customer.total_spent:.2f}\n"
        summary += f"   Last Visit: {customer.last_visit}\n\n"
        
        # Recent orders
        if customer.order_history:
            summary += f"📝 Recent Orders (last 3):\n"
            recent_orders = customer.order_history[-3:]
            for order in reversed(recent_orders):
                summary += f"   • {order.timestamp}: "
                item_names = [f"{item.item_name} x{item.quantity}" for item in order.items]
                summary += ", ".join(item_names)
                summary += f" (${order.total_price:.2f})\n"
        
        return summary
    
    def get_all_customer_ids(self) -> List[str]:
        """Get all customer IDs"""
        return list(self.customers.keys())
    
    def get_all_customers(self) -> List[CustomerProfile]:
        """Get all customer profiles"""
        return list(self.customers.values())
    
    def delete_customer(self, customer_id: str) -> bool:
        """Delete a customer profile"""
        if customer_id in self.customers:
            del self.customers[customer_id]
            self._save_database()
            return True
        return False


# Global customer database instance
customer_db = CustomerDatabase()


if __name__ == "__main__":
    # Demo the customer database
    db = CustomerDatabase("./data/test_customers.json")
    
    # Create sample customers
    print("Creating sample customers...")
    
    customer1 = db.create_customer(
        customer_id="cust_001",
        name="Alice Johnson",
        email="alice@example.com",
        phone="555-0101",
        allergens=["dairy", "nuts"]
    )
    print(f"Created: {customer1.name}")
    
    customer2 = db.create_customer(
        customer_id="cust_002",
        name="Bob Smith",
        email="bob@example.com",
        allergens=["gluten"]
    )
    print(f"Created: {customer2.name}")
    
    # Add orders
    print("\nAdding sample orders...")
    
    db.add_order(
        customer_id="cust_001",
        order_id="order_001",
        items=[
            OrderItem(
                item_id="main_004",
                item_name="Vegetable Stir Fry",
                quantity=1,
                price=13.99
            ),
            OrderItem(
                item_id="bev_001",
                item_name="Fresh Lemonade",
                quantity=1,
                price=3.99
            )
        ],
        total_price=17.98
    )
    
    # Print customer summary
    print("\n" + "="*60)
    print(db.get_customer_summary("cust_001"))
    print("="*60)
    print(db.get_customer_summary("cust_002"))
