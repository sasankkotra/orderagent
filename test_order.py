"""Test order placement with timestamp fix"""
from dotenv import load_dotenv
load_dotenv()

from agent import create_restaurant_agent
from customer_db import customer_db

# Create test customer
try:
    customer = customer_db.create_customer(
        customer_id='test_order_002',
        name='Order Test',
        allergens=['dairy', 'peanuts']
    )
    print(f"✅ Created customer: {customer.name}")
except ValueError:
    customer = customer_db.get_customer('test_order_002')
    print(f"✅ Using existing customer: {customer.name}")

# Create agent
print("\n🤖 Creating agent...")
agent = create_restaurant_agent(verbose=False)

# Start session
print("🤖 Starting session...")
greeting = agent.start_session('test_order_002')
print(f"✅ Session started: {greeting[:50]}...")

# Try to order
print("\n📝 Placing order for Fresh Fruit Sorbet...")
try:
    response = agent.chat('I want to order the Fresh Fruit Sorbet')
    print(f"✅ Agent response received ({len(response)} chars)")
    
    # Check if order was saved
    customer = customer_db.get_customer('test_order_002')
    print(f"\n📊 Order history: {len(customer.order_history)} orders")
    
    if customer.order_history:
        latest = customer.order_history[-1]
        print(f"✅ Latest order ID: {latest.order_id}")
        print(f"✅ Items: {[item.item_name for item in latest.items]}")
        print(f"✅ Total: ${latest.total_price:.2f}")
        print(f"✅ Timestamp: {latest.timestamp}")
        print("\n🎉 ORDER PLACEMENT SUCCESSFUL!")
    else:
        print("⚠️  No orders in history - check response:")
        print(response[:300])
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

agent.end_session()
