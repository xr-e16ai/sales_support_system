import json
import datetime
from typing import List, Dict, Optional

class CRM:
    def __init__(self, data_file: str = 'crm_data.json'):
        self.data_file = data_file
        self.load_data()

    def load_data(self):
        try:
            with open(self.data_file, 'r') as f:
                self.data = json.load(f)
        except FileNotFoundError:
            self.data = {"customers": []}
            self.save_data()

    def save_data(self):
        with open(self.data_file, 'w') as f:
            json.dump(self.data, f, indent=2)

    def authenticate_customer(self, email: str, password: str) -> Optional[Dict]:
        """Simple authentication - match email and password"""
        for customer in self.data['customers']:
            if customer['email'].lower() == email.lower() and customer['password'] == password:
                # Return customer data without password
                customer_data = customer.copy()
                customer_data.pop('password', None)
                # Mark as NOT new customer for returning users
                customer_data['is_new_customer'] = False
                return customer_data
        return None

    def get_customer_by_email(self, email: str) -> Optional[Dict]:
        for customer in self.data['customers']:
            if customer['email'].lower() == email.lower():
                customer_data = customer.copy()
                customer_data.pop('password', None)
                customer_data['is_new_customer'] = False
                return customer_data
        return None

    def auto_create_customer(self, email: str, password: str) -> Dict:
        """Automatically create a new Volkswagen customer account"""
        # Generate a name from email
        name_part = email.split('@')[0]
        name = name_part.replace('.', ' ').title()
        
        # Create sample Volkswagen vehicle for new customers
        sample_vehicles = [
            {
                "model": "Volkswagen Taigun 1.0 TSI",
                "variant": "Comfortline",
                "vin": f"WVWZZZ1HZSP{datetime.datetime.now().strftime('%H%M%S')}",
                "registration": "NEW-VEHICLE",
                "purchase_date": datetime.datetime.now().date().isoformat(),
                "warranty_end": (datetime.datetime.now() + datetime.timedelta(days=1460)).date().isoformat(),  # 4 years
                "last_service": datetime.datetime.now().date().isoformat(),
                "next_service_due": (datetime.datetime.now() + datetime.timedelta(days=180)).date().isoformat(),
                "service_center": "Volkswagen Authorized Center"
            }
        ]
        
        new_customer = {
            "email": email,
            "password": password,
            "name": name,
            "phone": "",
            "preferred_contact": "Email",
            "customer_since": datetime.datetime.now().date().isoformat(),
            "notes": [
                {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "author": "Volkswagen System",
                    "content": "New Volkswagen customer account automatically created"
                }
            ],
            "vehicles": sample_vehicles,
            "tickets": [],
            "previous_issues": ["New vehicle setup and support"]
        }

        self.data['customers'].append(new_customer)
        self.save_data()
        
        # Return without password but mark as new customer
        customer_data = new_customer.copy()
        customer_data.pop('password')
        customer_data['is_new_customer'] = True
        return customer_data

    def get_customer_by_ticket(self, ticket_id: str) -> Optional[Dict]:
        for customer in self.data['customers']:
            if ticket_id in customer.get('tickets', []):
                customer_data = customer.copy()
                customer_data.pop('password', None)
                customer_data['is_new_customer'] = False
                return customer_data
        return None

    def add_customer_note(self, email: str, author: str, content: str):
        customer = self.get_customer_by_email(email)
        if customer:
            note = {
                "timestamp": datetime.datetime.now().isoformat(),
                "author": author,
                "content": content
            }
            if 'notes' not in customer:
                customer['notes'] = []
            customer['notes'].append(note)
            self.save_data()
            return True
        return False

    def add_ticket_to_customer(self, email: str, ticket_id: str):
        for customer in self.data['customers']:
            if customer['email'].lower() == email.lower():
                if 'tickets' not in customer:
                    customer['tickets'] = []
                if ticket_id not in customer['tickets']:
                    customer['tickets'].append(ticket_id)
                    self.save_data()
                return True
        return False

    def add_issue_to_customer(self, email: str, issue: str):
        """Add a new issue to customer's previous issues"""
        for customer in self.data['customers']:
            if customer['email'].lower() == email.lower():
                if 'previous_issues' not in customer:
                    customer['previous_issues'] = []
                customer['previous_issues'].append(f"{issue} - {datetime.datetime.now().strftime('%Y-%m-%d')}")
                self.save_data()
                return True
        return False

    def get_warranty_status(self, email: str, vin: str = None) -> Dict:
        customer = self.get_customer_by_email(email)
        if not customer:
            return {"error": "Customer not found"}

        if vin:
            for vehicle in customer.get('vehicles', []):
                if vehicle.get('vin') == vin:
                    return {
                        "warranty_status": "Active" if datetime.datetime.now().date() < datetime.datetime.fromisoformat(vehicle.get('warranty_end')).date() else "Expired",
                        "warranty_end": vehicle.get('warranty_end'),
                        "vehicle_model": vehicle.get('model')
                    }
            return {"error": "Vehicle not found"}

        return {
            "customer_name": customer['name'],
            "vehicles": customer.get('vehicles', [])
        }

    def create_customer(self, email: str, name: str, phone: str = "", preferred_contact: str = "Email"):
        if self.get_customer_by_email(email):
            return {"error": "Customer already exists"}

        new_customer = {
            "email": email,
            "password": "1234",
            "name": name,
            "phone": phone,
            "preferred_contact": preferred_contact,
            "customer_since": datetime.datetime.now().date().isoformat(),
            "notes": [],
            "vehicles": [],
            "tickets": [],
            "previous_issues": []
        }

        self.data['customers'].append(new_customer)
        self.save_data()
        
        customer_data = new_customer.copy()
        customer_data.pop('password')
        customer_data['is_new_customer'] = True
        return customer_data

    def get_all_customers(self) -> List[Dict]:
        customers_without_passwords = []
        for customer in self.data['customers']:
            customer_data = customer.copy()
            customer_data.pop('password', None)
            customer_data['is_new_customer'] = False
            customers_without_passwords.append(customer_data)
        return customers_without_passwords

# Initialize CRM
crm_system = CRM()