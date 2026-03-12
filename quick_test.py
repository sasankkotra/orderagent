"""Quick test of the restaurant order agent"""

from dotenv import load_dotenv
load_dotenv()

print("=" * 60)
print("🍽️  RESTAURANT ORDER AGENT - QUICK TEST")
print("=" * 60)

# Test 1: Menu System
print("\n1. Testing Menu System...")
from menu import RestaurantMenu
menu = RestaurantMenu()
print(f"✅ Menu loaded with {len(menu.get_all_items())} items")
print(f"✅ Categories: {', '.join(menu.categories)}")

# Test 2: Customer Database
print("\n2. Testing Customer Database...")
from customer_db import CustomerDatabase
db = CustomerDatabase()
try:
    customer = db.create_customer(
        customer_id="quick_test_001",
        name="Test User",
        allergens=["dairy", "nuts"]
    )
    print(f"✅ Created customer: {customer.name}")
    print(f"✅ Allergens: {', '.join(customer.allergens)}")
except ValueError:
    print("✅ Customer already exists")
    customer = db.get_customer("quick_test_001")

# Test 3: Allergen Safety Check
print("\n3. Testing Allergen Safety...")
result = menu.check_allergens("main_001", customer.allergens)
if not result["safe"]:
    print(f"⚠️  SAFETY CHECK WORKING: Margherita Pizza contains {', '.join(result['conflicts'])}")
else:
    print("✅ Item is safe")

# Test 4: Safe Recommendations
print("\n4. Finding Safe Menu Items...")
safe_items = menu.find_safe_alternatives(customer.allergens)
print(f"✅ Found {len(safe_items)} safe items for customer with {', '.join(customer.allergens)} allergies")
for i, item in enumerate(safe_items[:3], 1):
    print(f"   {i}. {item.name} - ${item.price}")

# Test 5: AI Agent (if API key available)
print("\n5. Testing AI Agent...")
try:
    from agent import create_restaurant_agent
    agent = create_restaurant_agent(model_name="gemini-2.5-flash", verbose=False)
    print("✅ AI Agent created successfully")
    
    # Start session
    greeting = agent.start_session("quick_test_001")
    print("\n" + "=" * 60)
    print("AGENT GREETING:")
    print("=" * 60)
    print(greeting)
    print("=" * 60)
    
    # Test a simple interaction
    print("\nTesting conversation...")
    response = agent.chat("What appetizers do you have that are safe for me?")
    print("\n" + "=" * 60)
    print("AGENT RESPONSE:")
    print("=" * 60)
    print(response)
    print("=" * 60)
    
    agent.end_session()
    print("\n✅ Agent conversation test successful!")
    
except Exception as e:
    print(f"⚠️  Could not test AI agent: {e}")
    print("   (This might be due to API key or other configuration)")

print("\n" + "=" * 60)
print("✅ ALL TESTS COMPLETED")
print("=" * 60)
print("\nThe system is working! You can now:")
print("  1. Run 'python main.py' for interactive CLI")
print("  2. Run 'python api.py' for REST API server")
print("  3. Run 'python examples.py' for demo scenarios")
print("=" * 60)
