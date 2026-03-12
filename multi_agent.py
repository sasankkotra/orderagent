"""
Multi-Agent System for Restaurant
Implements specialized agents for different restaurant roles:
- Waiter Agent: Takes orders and interacts with customers
- Kitchen Agent: Manages food preparation and timing
- Billing Agent: Handles payments and receipts
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum

# LangChain 1.2+ imports
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.tools import tool
try:
    from langchain_core.pydantic_v1 import BaseModel, Field
except ImportError:
    try:
        from langchain.pydantic_v1 import BaseModel, Field
    except ImportError:
        from pydantic import BaseModel, Field

from customer_db import CustomerDatabase, customer_db
from menu import RestaurantMenu, restaurant_menu


class OrderStatus(str, Enum):
    """Order status in the kitchen"""
    PENDING = "pending"
    PREPARING = "preparing"
    READY = "ready"
    SERVED = "served"


class KitchenOrder(BaseModel):
    """Kitchen order tracking"""
    order_id: str
    customer_name: str
    items: List[str]
    status: OrderStatus
    start_time: datetime
    estimated_completion: datetime
    actual_completion: Optional[datetime] = None


# ============================================================================
# KITCHEN AGENT
# ============================================================================

KITCHEN_AGENT_PROMPT = """You are the Kitchen Manager AI for a restaurant.

Your responsibilities:
1. Receive and track orders from the waiter
2. Manage cooking queue and prioritization
3. Estimate preparation times
4. Notify when orders are ready
5. Handle special requests and dietary restrictions

You have access to:
- Menu items with preparation times
- Current kitchen queue
- Order status tracking

Always be efficient and communicate clearly about timing and capacity.
"""


class KitchenAgent:
    """Kitchen management agent"""
    
    def __init__(self, menu: RestaurantMenu):
        self.menu = menu
        self.orders: Dict[str, KitchenOrder] = {}
        self.llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)
    
    def receive_order(self, order_id: str, customer_name: str, items: List[str]) -> Dict[str, Any]:
        """Receive a new order from waiter"""
        # Calculate total preparation time
        total_prep_time = 0
        for item_name in items:
            item = self.menu.get_item_by_name(item_name)
            if item:
                total_prep_time = max(total_prep_time, item.preparation_time)
        
        # Add buffer for multiple items
        if len(items) > 1:
            total_prep_time += 5
        
        start_time = datetime.now()
        estimated_completion = start_time + timedelta(minutes=total_prep_time)
        
        # Create kitchen order
        kitchen_order = KitchenOrder(
            order_id=order_id,
            customer_name=customer_name,
            items=items,
            status=OrderStatus.PENDING,
            start_time=start_time,
            estimated_completion=estimated_completion
        )
        
        self.orders[order_id] = kitchen_order
        
        return {
            "order_id": order_id,
            "status": "received",
            "queue_position": len([o for o in self.orders.values() if o.status in [OrderStatus.PENDING, OrderStatus.PREPARING]]),
            "estimated_time": total_prep_time,
            "estimated_completion": estimated_completion.strftime("%H:%M")
        }
    
    def start_cooking(self, order_id: str) -> bool:
        """Start preparing an order"""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.PREPARING
            return True
        return False
    
    def complete_order(self, order_id: str) -> bool:
        """Mark order as ready"""
        if order_id in self.orders:
            self.orders[order_id].status = OrderStatus.READY
            self.orders[order_id].actual_completion = datetime.now()
            return True
        return False
    
    def get_order_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an order"""
        if order_id not in self.orders:
            return None
        
        order = self.orders[order_id]
        time_remaining = (order.estimated_completion - datetime.now()).seconds // 60
        
        return {
            "order_id": order_id,
            "customer": order.customer_name,
            "items": order.items,
            "status": order.status.value,
            "estimated_time_remaining": max(0, time_remaining)
        }
    
    def get_queue(self) -> List[Dict[str, Any]]:
        """Get current kitchen queue"""
        active_orders = [
            o for o in self.orders.values() 
            if o.status in [OrderStatus.PENDING, OrderStatus.PREPARING]
        ]
        
        return [
            {
                "order_id": o.order_id,
                "customer": o.customer_name,
                "items": o.items,
                "status": o.status.value,
                "time_in_queue": (datetime.now() - o.start_time).seconds // 60
            }
            for o in sorted(active_orders, key=lambda x: x.start_time)
        ]


# ============================================================================
# BILLING AGENT
# ============================================================================

BILLING_AGENT_PROMPT = """You are the Billing Manager AI for a restaurant.

Your responsibilities:
1. Calculate order totals with tax and tips
2. Process payments
3. Generate receipts
4. Track revenue and analytics
5. Handle discounts and promotions

Always be accurate with calculations and provide clear receipts.
Tax rate is 8.5%. Suggest tip amounts (15%, 18%, 20%).
"""


class BillingAgent:
    """Billing and payment agent"""
    
    def __init__(self, customer_db: CustomerDatabase, menu: RestaurantMenu):
        self.customer_db = customer_db
        self.menu = menu
        self.tax_rate = 0.085
        self.llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.1)
    
    def calculate_bill(self, order_id: str, customer_id: str, tip_percentage: float = 0.18) -> Dict[str, Any]:
        """Calculate total bill with tax and tip"""
        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            return {"error": "Customer not found"}
        
        # Find order in history
        order = None
        for o in customer.order_history:
            if o.order_id == order_id:
                order = o
                break
        
        if not order:
            return {"error": "Order not found"}
        
        # Calculate amounts
        subtotal = order.total_price
        tax = subtotal * self.tax_rate
        tip = subtotal * tip_percentage
        total = subtotal + tax + tip
        
        return {
            "order_id": order_id,
            "customer_name": customer.name,
            "items": [{"name": item.item_name, "price": item.price, "qty": item.quantity} for item in order.items],
            "subtotal": round(subtotal, 2),
            "tax": round(tax, 2),
            "tax_rate": f"{self.tax_rate * 100}%",
            "tip": round(tip, 2),
            "tip_percentage": f"{tip_percentage * 100}%",
            "total": round(total, 2),
            "timestamp": order.timestamp
        }
    
    def generate_receipt(self, order_id: str, customer_id: str, tip_percentage: float = 0.18) -> str:
        """Generate formatted receipt"""
        bill = self.calculate_bill(order_id, customer_id, tip_percentage)
        
        if "error" in bill:
            return f"Error: {bill['error']}"
        
        receipt = f"""
╔════════════════════════════════════════════╗
║          RESTAURANT ORDER RECEIPT          ║
╚════════════════════════════════════════════╝

Order ID: {bill['order_id']}
Customer: {bill['customer_name']}
Date: {bill['timestamp']}

────────────────────────────────────────────
ITEMS
────────────────────────────────────────────
"""
        
        for item in bill['items']:
            receipt += f"{item['name']:<30} ${item['price']:>8.2f}\n"
        
        receipt += f"""
────────────────────────────────────────────
Subtotal:                      ${bill['subtotal']:>8.2f}
Tax ({bill['tax_rate']}):                    ${bill['tax']:>8.2f}
Tip ({bill['tip_percentage']}):                   ${bill['tip']:>8.2f}
────────────────────────────────────────────
TOTAL:                         ${bill['total']:>8.2f}
════════════════════════════════════════════

Thank you for dining with us! 😊
        """
        
        return receipt
    
    def get_revenue_stats(self) -> Dict[str, Any]:
        """Get revenue statistics"""
        customers = self.customer_db.get_all_customers()
        
        total_revenue = sum(c.total_spent for c in customers)
        total_orders = sum(c.total_orders for c in customers)
        
        # Add estimated tax and tip
        estimated_tax = total_revenue * self.tax_rate
        estimated_tip = total_revenue * 0.18  # Assume average 18% tip
        total_with_tax_tip = total_revenue + estimated_tax + estimated_tip
        
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0
        
        return {
            "total_orders": total_orders,
            "total_customers": len(customers),
            "subtotal_revenue": round(total_revenue, 2),
            "estimated_tax_collected": round(estimated_tax, 2),
            "estimated_tips": round(estimated_tip, 2),
            "total_revenue": round(total_with_tax_tip, 2),
            "average_order_value": round(avg_order_value, 2)
        }


# ============================================================================
# MULTI-AGENT ORCHESTRATOR
# ============================================================================

class RestaurantOrchestrator:
    """Orchestrates multiple specialized agents"""
    
    def __init__(
        self,
        menu: RestaurantMenu = None,
        customer_db: CustomerDatabase = None
    ):
        self.menu = menu or restaurant_menu
        self.customer_db = customer_db or customer_db
        
        # Initialize specialized agents
        self.kitchen_agent = KitchenAgent(self.menu)
        self.billing_agent = BillingAgent(self.customer_db, self.menu)
    
    def process_order_workflow(
        self,
        order_id: str,
        customer_id: str,
        items: List[str]
    ) -> Dict[str, Any]:
        """Complete order workflow across all agents"""
        customer = self.customer_db.get_customer(customer_id)
        if not customer:
            return {"error": "Customer not found"}
        
        # 1. Send to kitchen
        kitchen_response = self.kitchen_agent.receive_order(
            order_id=order_id,
            customer_name=customer.name,
            items=items
        )
        
        # 2. Start cooking
        self.kitchen_agent.start_cooking(order_id)
        
        # Return workflow status
        return {
            "order_id": order_id,
            "customer": customer.name,
            "items": items,
            "kitchen_status": kitchen_response,
            "workflow_stage": "sent_to_kitchen",
            "message": f"Order sent to kitchen. Estimated time: {kitchen_response['estimated_time']} minutes"
        }
    
    def complete_order_workflow(
        self,
        order_id: str,
        customer_id: str,
        tip_percentage: float = 0.18
    ) -> Dict[str, Any]:
        """Complete order and generate bill"""
        # Mark as ready in kitchen
        self.kitchen_agent.complete_order(order_id)
        
        # Generate bill
        bill = self.billing_agent.calculate_bill(order_id, customer_id, tip_percentage)
        receipt = self.billing_agent.generate_receipt(order_id, customer_id, tip_percentage)
        
        return {
            "order_id": order_id,
            "kitchen_status": "completed",
            "bill": bill,
            "receipt": receipt
        }
    
    def get_restaurant_status(self) -> Dict[str, Any]:
        """Get overall restaurant status"""
        kitchen_queue = self.kitchen_agent.get_queue()
        revenue_stats = self.billing_agent.get_revenue_stats()
        
        return {
            "kitchen": {
                "active_orders": len(kitchen_queue),
                "queue": kitchen_queue
            },
            "billing": revenue_stats,
            "timestamp": datetime.now().isoformat()
        }


# Demo and testing
if __name__ == "__main__":
    from rich.console import Console
    from rich.panel import Panel
    import json
    
    console = Console()
    
    # Create orchestrator
    orchestrator = RestaurantOrchestrator()
    
    # Create test customer
    try:
        customer = customer_db.create_customer(
            customer_id="multi_test_001",
            name="Test Customer",
            allergens=["dairy"]
        )
    except ValueError:
        customer = customer_db.get_customer("multi_test_001")
    
    # Add a test order
    from customer_db import OrderItem
    customer_db.add_order(
        customer_id="multi_test_001",
        order_id="ORD_MULTI_001",
        items=[
            OrderItem(item_id="main_004", item_name="Vegetable Stir Fry", quantity=1, price=13.99),
            OrderItem(item_id="bev_001", item_name="Fresh Lemonade", quantity=1, price=3.99)
        ],
        total_price=17.98
    )
    
    console.print("\n[bold cyan]🏪 Multi-Agent Restaurant System Demo[/bold cyan]\n")
    
    # Test order workflow
    console.print("[yellow]1. Processing order through kitchen...[/yellow]")
    workflow = orchestrator.process_order_workflow(
        order_id="ORD_MULTI_002",
        customer_id="multi_test_001",
        items=["Margherita Pizza", "Caesar Salad"]
    )
    console.print(Panel(json.dumps(workflow, indent=2), title="Order Workflow"))
    
    # Test kitchen status
    console.print("\n[yellow]2. Checking kitchen status...[/yellow]")
    status = orchestrator.get_restaurant_status()
    console.print(Panel(json.dumps(status, indent=2), title="Restaurant Status"))
    
    # Test billing
    console.print("\n[yellow]3. Generating receipt...[/yellow]")
    completion = orchestrator.complete_order_workflow(
        order_id="ORD_MULTI_001",
        customer_id="multi_test_001",
        tip_percentage=0.20
    )
    console.print(Panel(completion["receipt"], title="Receipt", border_style="green"))
