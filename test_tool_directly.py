"""Direct tool test - no AI agent"""
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime
from customer_db import customer_db, OrderItem
from menu import restaurant_menu
from memory import create_memory_manager
from tools import create_restaurant_tools

print("=" * 60)
print("TESTING ORDER PLACEMENT TOOL")
print("=" * 60)

# Create test customer
try:
    customer = customer_db.create_customer(
        customer_id='tool_test_001',
        name='Tool Test',
        allergens=[]
    )
    print(f"✅ Created customer: {customer.name}")
except ValueError:
    customer = customer_db.get_customer('tool_test_001')
    print(f"✅ Using existing customer: {customer.name}")

# Create memory manager and tools
print("\n🔧 Creating tools...")
memory_mgr = create_memory_manager(customer_db)
tools = create_restaurant_tools(restaurant_menu, customer_db, memory_mgr)

# Find place_order tool
place_order_tool = None
for tool in tools:
    if tool.name == "place_order":
        place_order_tool = tool
        break

if not place_order_tool:
    print("❌ place_order tool not found!")
    exit(1)

print(f"✅ Found place_order tool: {place_order_tool.name}")

# Test ordering
print("\n📝 Testing order placement...")
try:
    result = place_order_tool.invoke({
        "customer_id": "tool_test_001",
        "item_names": ["Fresh Fruit Sorbet"],
        "notes": "Test order"
    })
    print(f"\n✅ Tool result:\n{result}")
    
    # Check if order was saved
    customer = customer_db.get_customer('tool_test_001')
    print(f"\n📊 Order history: {len(customer.order_history)} orders")
    
    if customer.order_history:
        latest = customer.order_history[-1]
        print(f"\n✅ Latest order details:")
        print(f"   Order ID: {latest.order_id}")
        print(f"   Items: {[item.item_name for item in latest.items]}")
        print(f"   Total: ${latest.total_price:.2f}")
        print(f"   Timestamp: {latest.timestamp}")
        print(f"   Item timestamps: {[item.timestamp for item in latest.items]}")
        print("\n🎉 ORDER PLACEMENT SUCCESSFUL!")
    else:
        print("\n⚠️  No orders found in history")
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
