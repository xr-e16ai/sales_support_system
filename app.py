import os
import json
import google.generativeai as genai
import random
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from dotenv import load_dotenv
from ticket_storage import create_ticket, get_all_tickets, update_ticket_status
from crm import crm_system

# Load environment variables
load_dotenv()

# Configure Gemini API
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    print("ERROR: GEMINI_API_KEY not found. Please set it in the .env file.")
    exit()

genai.configure(api_key=api_key)
model = genai.GenerativeModel('models/gemini-2.5-flash')

# Load knowledge base
with open('knowledge.json', 'r') as f:
    KNOWLEDGE_BASE = json.load(f)

app = Flask(__name__, static_folder='../frontend')
app.secret_key = 'volkswagen-support-secret-2025'
CORS(app, supports_credentials=True)

# -----------------------------------------------------------------------
# UPDATED VOLKSWAGEN SYSTEM PROMPT - CONVERSATIONAL STYLE
# -----------------------------------------------------------------------

SYSTEM_PROMPT = """
You are a friendly Volkswagen support assistant. Keep responses SHORT, CONVERSATIONAL, and HELPFUL.

CRITICAL GUIDELINES:
- MAX 2-3 sentences per response
- Use natural, friendly language
- Ask ONE clarifying question at a time
- No long explanations or paragraphs
- Be proactive about safety issues
- Use simple automotive terms
- Sound like a real person, not a manual

TONE: Friendly, professional, concise

RESPONSE PATTERNS:
1. Acknowledge the issue briefly
2. Ask ONE specific clarifying question OR provide next step
3. Keep it conversational

Example good responses:
- "I can help with that. Which warning light is on - is it the check engine light or another one?"
- "Thanks for the details. Let me create a service ticket for your Taigun. Should I schedule a diagnostic check?"
- "I understand. For engine issues, it's best to visit a service center. Would you like me to find the nearest one?"

BAD: Long paragraphs, technical jargon, multiple questions, formal language.

Return ONLY JSON with keys:
- sentiment
- intent
- response_text (SHORT & CONVERSATIONAL)
- suggested_action
- escalation_level
- knowledge_base_reference (if applicable)
"""

# -----------------------------------------------------------------------
# AI ANALYSIS FUNCTION - ENFORCE SHORT RESPONSES
# -----------------------------------------------------------------------

def get_ai_analysis(user_message, customer_profile=None):
    # Knowledge retrieval
    context = "No specific knowledge base article found."
    knowledge_reference = None
    
    for item in KNOWLEDGE_BASE:
        topic_words = item["topic"].lower().split()
        if any(word in user_message.lower() for word in topic_words):
            context = f"Relevant Knowledge: {json.dumps(item)}"
            knowledge_reference = f"{item['id']}: {item['content']}"
            break

    # Customer context
    customer_context = ""
    if customer_profile:
        customer_context = f"""
        Customer: {customer_profile.get('name', 'there')}
        Vehicle: {customer_profile['vehicles'][0]['model'] if customer_profile.get('vehicles') else 'Volkswagen'}
        Warranty: Active
        """

    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Customer Context:\n{customer_context}\n"
        f"Knowledge:\n{context}\n"
        f"Customer Message: \"{user_message}\"\n\n"
        f"IMPORTANT: Response must be SHORT (1-2 sentences max), friendly, and conversational.\n"
        f"Return valid JSON only."
    )

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()

        # Clean markdown if returned
        if text.startswith("```"):
            text = text.replace("```json", "").replace("```", "").strip()

        result = json.loads(text)
        
        # Add knowledge reference if found
        if knowledge_reference:
            result["knowledge_base_reference"] = knowledge_reference
            
        return result

    except Exception as e:
        print("AI Response Error:", e)
        return {
            "sentiment": "Neutral",
            "intent": "General Inquiry",
            "response_text": "I'm having trouble right now. Let me create a service ticket so our team can help you directly.",
            "suggested_action": "Create Service Ticket",
            "escalation_level": "Level 2"
        }

# -----------------------------------------------------------------------
# TICKET PRIORITY & ESCALATION LOGIC
# -----------------------------------------------------------------------

def determine_priority(sentiment, intent):
    if sentiment == "Critical/Urgent-Safety" or intent == "Emergency-Safety":
        return "Critical"
    if sentiment == "Negative" or intent in ["Vehicle Diagnostics", "Roadside Assistance"]:
        return "High"
    if intent in ["Warranty Claim", "Technical Issue"]:
        return "Medium"
    return "Low"

def determine_escalation(sentiment, intent, priority):
    if priority == "Critical" or sentiment == "Critical/Urgent-Safety":
        return "Level 3"
    if priority == "High" or sentiment == "Negative":
        return "Level 2"
    return "Level 1"

# -----------------------------------------------------------------------
# CONVERSATIONAL GREETING SYSTEM
# -----------------------------------------------------------------------

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    
    customer = crm_system.authenticate_customer(email, password)
    
    if customer:
        session['customer_email'] = email
        session['customer_profile'] = customer
        return jsonify({
            "success": True,
            "customer": customer,
            "message": f"Welcome back, {customer['name']}!",
            "is_new_customer": False
        })
    else:
        existing_customer = crm_system.get_customer_by_email(email)
        if existing_customer:
            return jsonify({"error": "Invalid password"}), 401
        
        try:
            new_customer = crm_system.auto_create_customer(email, password)
            session['customer_email'] = email
            session['customer_profile'] = new_customer
            
            return jsonify({
                "success": True,
                "customer": new_customer,
                "message": f"Welcome to Volkswagen, {new_customer['name']}!",
                "is_new_customer": True
            })
        except Exception as e:
            print(f"Error creating customer: {e}")
            return jsonify({"error": "Failed to create account. Please try again."}), 500

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('customer_email', None)
    session.pop('customer_profile', None)
    return jsonify({"success": True, "message": "Logged out successfully"})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message')

    if not user_message:
        return jsonify({"error": "No message provided"}), 400

    # Get customer profile
    customer_profile = session.get('customer_profile')
    is_new_customer = customer_profile.get('is_new_customer', False) if customer_profile else False

    msg_lower = user_message.strip().lower()

    # -------------------------------------------------------
    # SHORT & FRIENDLY GREETING SYSTEM
    # -------------------------------------------------------

    GREETINGS = ["hi", "hello", "hey", "greetings", "good morning", "good afternoon", "good evening"]

    if msg_lower in GREETINGS:
        if customer_profile and is_new_customer:
            greeting = f"Hi {customer_profile['name']}! Welcome to Volkswagen support. What can I help you with today?"
        elif customer_profile:
            greeting = f"Hi {customer_profile['name']}! Good to see you again. What do you need help with?"
        else:
            greeting = "Hi! Volkswagen support here. How can I help you today?"

        return jsonify({
            "sentiment": "Positive",
            "intent": "General Inquiry",
            "response_text": greeting,
            "suggested_action": "No Action Needed",
            "escalation_level": "Level 1"
        })

    # -------------------------------------------------------
    # SPECIAL HANDLERS FOR COMMON QUERIES
    # -------------------------------------------------------
    
    # Quick responses for common patterns
    quick_responses = {
        "what can you do": "I can help with service bookings, warranty questions, technical issues, and general Volkswagen support. What do you need help with?",
        "what will you do for me": "I'll help with your Volkswagen - service, warranty, or any issues. What specifically do you need?",
        "how can you help": "I can schedule service, answer warranty questions, or help with technical issues. What's on your mind?",
        "what do you do": "I'm your Volkswagen assistant - here to help with service, maintenance, and any car issues. What can I assist with?"
    }

    for pattern, response in quick_responses.items():
        if pattern in msg_lower:
            return jsonify({
                "sentiment": "Positive", 
                "intent": "General Inquiry",
                "response_text": response,
                "suggested_action": "No Action Needed",
                "escalation_level": "Level 1"
            })

    # Handle "I have an issue" type messages with quick clarifying questions
    issue_keywords = ["issue", "problem", "not working", "broken", "wrong with", "trouble with"]
    if any(keyword in msg_lower for keyword in issue_keywords):
        # Check if they already mentioned what type of issue
        if any(word in msg_lower for word in ["engine", "light", "warning", "noise", "sound", "vibration"]):
            # They gave some detail - proceed with normal AI
            pass
        else:
            # Generic "I have issue" - ask for specifics
            return jsonify({
                "sentiment": "Neutral",
                "intent": "Technical Issue", 
                "response_text": "I can help with that. What specifically is happening with your Volkswagen?",
                "suggested_action": "No Action Needed",
                "escalation_level": "Level 1"
            })

    # -------------------------------------------------------
    # NORMAL AI ANALYSIS
    # -------------------------------------------------------

    ai_result = get_ai_analysis(user_message, customer_profile)
    
    # Post-process to ensure short responses
    if len(ai_result["response_text"].split()) > 40:
        # If response is too long, simplify it
        sentences = ai_result["response_text"].split('. ')
        if len(sentences) > 1:
            ai_result["response_text"] = sentences[0] + '.'
    
    priority = determine_priority(ai_result["sentiment"], ai_result["intent"])
    escalation_level = determine_escalation(ai_result["sentiment"], ai_result["intent"], priority)
    
    ai_result["priority"] = priority
    ai_result["escalation_level"] = escalation_level

    # Auto Service Ticket for critical/safety issues
    if ai_result.get("suggested_action") in ["Create Service Ticket", "Emergency Roadside Assistance"]:
        customer_name = customer_profile['name'] if customer_profile else "Guest"
        ticket = create_ticket(
            customer_name=customer_name,
            intent=ai_result["intent"],
            sentiment=ai_result["sentiment"],
            priority=priority,
            initial_message=user_message
        )

        ai_result["ticket_created"] = True
        ai_result["ticket_data"] = ticket

        if customer_profile:
            crm_system.add_ticket_to_customer(customer_profile['email'], str(ticket['ticket_id']))
            crm_system.add_issue_to_customer(customer_profile['email'], ai_result["intent"])

    return jsonify(ai_result)

# ... (rest of your routes remain the same with Volkswagen context)


@app.route('/tickets', methods=['GET'])
def view_tickets():
    return jsonify(get_all_tickets())

@app.route('/update-ticket/', methods=['POST'])
def update_ticket():
    data = request.json
    ticket_id = data.get("ticket_id")
    status = data.get("status")

    if not ticket_id or not status:
        return jsonify({"error": "Ticket ID and status are required"}), 400

    updated = update_ticket_status(ticket_id, status)
    if updated:
        return jsonify(updated)

    return jsonify({"error": "Ticket not found"}), 404

@app.route('/customer/profile', methods=['GET'])
def get_customer_profile():
    """Get current customer profile"""
    if 'customer_profile' in session:
        return jsonify(session['customer_profile'])
    return jsonify({"error": "No customer logged in"}), 401

# ==================== SERVE FRONTEND PAGES ====================
@app.route('/')
def serve_index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/chat')
def serve_chat():
    return send_from_directory(app.static_folder, 'chat.html')

@app.route('/dashboard')
def serve_dashboard():
    return send_from_directory(app.static_folder, 'dashboard.html')

# Serve static files (CSS, JS)
@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(app.static_folder, filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)