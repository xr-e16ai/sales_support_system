import datetime
import random

# In-memory storage for tickets. In a real app, this would be a database.
TICKETS = {}
AGENTS = ["Alice", "Bob", "Charlie", "Diana"]

def create_ticket(customer_name, intent, sentiment, priority, initial_message):
    """Creates a new ticket and stores it in memory."""
    ticket_id = int(datetime.datetime.now().timestamp())
    
    # Determine escalation level based on priority
    if priority in ["Critical"]:
        escalation_level = "Level 3"
        assigned_agent = random.choice(AGENTS)
        status = "Assigned"
    elif priority in ["High"]:
        escalation_level = "Level 2" 
        assigned_agent = random.choice(AGENTS)
        status = "Assigned"
    else:
        escalation_level = "Level 1"
        assigned_agent = "Unassigned"
        status = "Open"
    
    ticket = {
        "ticket_id": ticket_id,
        "customer_name": customer_name or "N/A",
        "issue_intent": intent,
        "sentiment_level": sentiment,
        "priority": priority,
        "escalation_level": escalation_level,
        "status": status,
        "assigned_agent": assigned_agent,
        "messages": [initial_message],
        "created_at": datetime.datetime.now().isoformat()
    }

    TICKETS[ticket_id] = ticket
    print(f"Ticket created: {ticket}")
    return ticket

def get_all_tickets():
    """Returns all tickets, newest first."""
    return sorted(TICKETS.values(), key=lambda x: x['created_at'], reverse=True)

def update_ticket_status(ticket_id, new_status, new_agent=None):
    """Updates the status or agent of a ticket."""
    ticket_id = int(ticket_id)
    if ticket_id in TICKETS:
        TICKETS[ticket_id]['status'] = new_status
        if new_agent:
            TICKETS[ticket_id]['assigned_agent'] = new_agent
        return TICKETS[ticket_id]
    return None

# Create a dummy ticket for demonstration purposes on startup
create_ticket(
    "Initial Demo", 
    "General Inquiry", 
    "Neutral", 
    "Low", 
    "This is a sample ticket to show the dashboard is working."
)