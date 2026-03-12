"""
Main CLI Interface for Restaurant Order Agent
Interactive command-line interface for testing and using the agent.
"""

import os
import sys
from typing import Optional
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt, Confirm
from rich.table import Table

from agent import create_restaurant_agent, RestaurantAgent
from customer_db import customer_db, CustomerDatabase
from menu import restaurant_menu
from memory import create_memory_manager

# Load environment
load_dotenv()

# Rich console for beautiful output
console = Console()


class RestaurantCLI:
    """Interactive CLI for the restaurant order agent"""
    
    def __init__(self):
        self.agent: Optional[RestaurantAgent] = None
        self.current_customer_id: Optional[str] = None
        self.session_active = False
    
    def display_banner(self):
        """Display welcome banner"""
        banner = """
        ╔═══════════════════════════════════════════════════════════╗
        ║                                                           ║
        ║          🍽️  AI RESTAURANT ORDER AGENT  🍽️              ║
        ║                                                           ║
        ║     Intelligent order taking with customer memory         ║
        ║                                                           ║
        ╚═══════════════════════════════════════════════════════════╝
        """
        console.print(banner, style="bold blue")
    
    def initialize_agent(self):
        """Initialize the AI agent"""
        try:
            console.print("\n[yellow]🔧 Initializing AI agent...[/yellow]")
            
            # Check for Google API key
            if not os.getenv("GOOGLE_API_KEY"):
                console.print("[red]❌ Error: GOOGLE_API_KEY not found in environment![/red]")
                console.print("[yellow]Please set your Google API key in .env file[/yellow]")
                sys.exit(1)
            
            # Create agent
            self.agent = create_restaurant_agent(
                model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                temperature=0.7,
                verbose=False
            )
            
            console.print("[green]✅ Agent initialized successfully![/green]\n")
            
        except Exception as e:
            console.print(f"[red]❌ Error initializing agent: {e}[/red]")
            sys.exit(1)
    
    def show_main_menu(self):
        """Display main menu options"""
        console.print("\n[bold cyan]═══════════════ MAIN MENU ═══════════════[/bold cyan]")
        console.print("1. 👤 Start New Session (Existing Customer)")
        console.print("2. ➕ Create New Customer")
        console.print("3. 📋 View All Customers")
        console.print("4. 🍽️  View Restaurant Menu")
        console.print("5. 📊 View Statistics")
        console.print("6. 🚪 Exit")
        console.print("[bold cyan]═════════════════════════════════════════[/bold cyan]\n")
    
    def create_customer(self):
        """Create a new customer profile"""
        console.print("\n[bold yellow]➕ Create New Customer[/bold yellow]\n")
        
        customer_id = Prompt.ask("Customer ID (e.g., cust_001)")
        name = Prompt.ask("Customer Name")
        email = Prompt.ask("Email (optional, press Enter to skip)", default="")
        phone = Prompt.ask("Phone (optional, press Enter to skip)", default="")
        
        # Allergens
        console.print("\n[yellow]Enter allergens (comma-separated, or press Enter for none):[/yellow]")
        allergens_input = Prompt.ask("Allergens", default="")
        allergens = [a.strip() for a in allergens_input.split(",")] if allergens_input else []
        
        try:
            customer = customer_db.create_customer(
                customer_id=customer_id,
                name=name,
                email=email if email else None,
                phone=phone if phone else None,
                allergens=allergens
            )
            
            console.print(f"\n[green]✅ Customer {name} created successfully![/green]")
            
            # Show summary
            console.print(Panel(customer_db.get_customer_summary(customer_id), title="Customer Profile"))
            
            # Ask if they want to start a session
            if Confirm.ask("\nStart a session with this customer now?"):
                self.start_session(customer_id)
                
        except ValueError as e:
            console.print(f"[red]❌ Error: {e}[/red]")
    
    def list_customers(self):
        """List all customers"""
        customers = customer_db.get_all_customers()
        
        if not customers:
            console.print("[yellow]No customers found in database[/yellow]")
            return
        
        table = Table(title="🏪 All Customers", show_header=True, header_style="bold magenta")
        table.add_column("ID", style="dim")
        table.add_column("Name", style="cyan")
        table.add_column("Orders", justify="right")
        table.add_column("Total Spent", justify="right")
        table.add_column("Allergens", style="red")
        
        for customer in customers:
            allergens_str = ", ".join(customer.allergens) if customer.allergens else "None"
            table.add_row(
                customer.customer_id,
                customer.name,
                str(customer.total_orders),
                f"${customer.total_spent:.2f}",
                allergens_str
            )
        
        console.print("\n")
        console.print(table)
    
    def view_menu(self):
        """Display restaurant menu"""
        console.print(Panel(restaurant_menu.get_menu_summary(), title="🍽️  Restaurant Menu", border_style="green"))
    
    def view_statistics(self):
        """Display system statistics"""
        customers = customer_db.get_all_customers()
        total_orders = sum(c.total_orders for c in customers)
        total_revenue = sum(c.total_spent for c in customers)
        
        stats = f"""
📊 System Statistics
────────────────────
Total Customers: {len(customers)}
Total Orders: {total_orders}
Total Revenue: ${total_revenue:.2f}
Menu Items: {len(restaurant_menu.get_all_items())}
Menu Categories: {len(restaurant_menu.categories)}
        """
        
        console.print(Panel(stats, title="Statistics", border_style="cyan"))
    
    def start_session(self, customer_id: Optional[str] = None):
        """Start an interactive session with a customer"""
        if not customer_id:
            # Show available customers
            customers = customer_db.get_all_customers()
            if not customers:
                console.print("[yellow]No customers found. Please create a customer first.[/yellow]")
                return
            
            # Ask which customer
            console.print("\n[bold yellow]Available Customers:[/bold yellow]")
            for i, customer in enumerate(customers, 1):
                allergen_info = f" (Allergens: {', '.join(customer.allergens)})" if customer.allergens else ""
                console.print(f"{i}. {customer.name} [{customer.customer_id}]{allergen_info}")
            
            customer_id = Prompt.ask("\nEnter Customer ID")
        
        # Verify customer exists
        customer = customer_db.get_customer(customer_id)
        if not customer:
            console.print(f"[red]❌ Customer {customer_id} not found[/red]")
            return
        
        # Start session
        console.print(f"\n[green]Starting session with {customer.name}...[/green]\n")
        greeting = self.agent.start_session(customer_id)
        
        self.current_customer_id = customer_id
        self.session_active = True
        
        # Display greeting
        console.print(Panel(greeting, title=f"🤖 AI Waiter → {customer.name}", border_style="blue"))
        
        # Enter chat loop
        self.chat_loop()
    
    def chat_loop(self):
        """Interactive chat loop"""
        console.print("\n[dim]Type 'quit', 'exit', or 'bye' to end session[/dim]\n")
        
        while self.session_active:
            try:
                # Get user input
                user_message = Prompt.ask(f"\n[bold green]{customer_db.get_customer(self.current_customer_id).name}[/bold green]")
                
                # Check for exit commands
                if user_message.lower() in ['quit', 'exit', 'bye', 'goodbye']:
                    farewell = self.agent.end_session()
                    console.print(f"\n[yellow]{farewell}[/yellow]\n")
                    self.session_active = False
                    break
                
                # Get agent response
                console.print("\n[dim]🤔 Agent thinking...[/dim]")
                response = self.agent.chat(user_message)
                
                # Extract text from response (handle new Gemini format)
                if isinstance(response, list):
                    # New format: list of dicts with 'text' field
                    response_text = ""
                    for item in response:
                        if isinstance(item, dict) and 'text' in item:
                            response_text += item['text']
                    response = response_text if response_text else str(response)
                elif isinstance(response, dict) and 'text' in response:
                    response = response['text']
                
                # Display response
                console.print(Panel(response, title="🤖 AI Waiter", border_style="blue"))
                
            except KeyboardInterrupt:
                console.print("\n\n[yellow]Session interrupted. Goodbye![/yellow]")
                self.agent.end_session()
                self.session_active = False
                break
            except Exception as e:
                console.print(f"\n[red]❌ Error: {e}[/red]")
    
    def run(self):
        """Main run loop"""
        self.display_banner()
        self.initialize_agent()
        
        while True:
            try:
                self.show_main_menu()
                choice = Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5", "6"])
                
                if choice == "1":
                    self.start_session()
                elif choice == "2":
                    self.create_customer()
                elif choice == "3":
                    self.list_customers()
                elif choice == "4":
                    self.view_menu()
                elif choice == "5":
                    self.view_statistics()
                elif choice == "6":
                    console.print("\n[yellow]👋 Thank you for using Restaurant Order Agent![/yellow]\n")
                    break
                    
            except KeyboardInterrupt:
                console.print("\n\n[yellow]Goodbye![/yellow]")
                break
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")


def main():
    """Main entry point"""
    cli = RestaurantCLI()
    cli.run()


if __name__ == "__main__":
    main()
