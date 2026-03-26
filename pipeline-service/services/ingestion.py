import requests
from sqlalchemy.orm import Session
from models.customer import Customer
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class IngestionService:
    def __init__(self, flask_url: str = "http://mock-server:5000"):
        self.flask_url = flask_url
        self.batch_size = 10
    
    def fetch_all_customers(self):
        """Fetch all customers from Flask API with pagination"""
        all_customers = []
        page = 1
        
        while True:
            try:
                response = requests.get(
                    f"{self.flask_url}/api/customers",
                    params={"page": page, "limit": self.batch_size},
                    timeout=5
                )
                response.raise_for_status()
                
                data = response.json()
                customers = data.get('data', [])
                
                if not customers:
                    break
                
                all_customers.extend(customers)
                
                # Check if we've fetched all pages
                if len(customers) < self.batch_size:
                    break
                
                page += 1
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching customers from Flask: {e}")
                raise
        
        return all_customers
    
    def upsert_customers(self, db: Session, customers: list):
        """Upsert customers into database (works with both SQLite and PostgreSQL)"""
        if not customers:
            return 0
        
        processed = 0
        
        try:
            for customer_data in customers:
                # Parse dates
                date_of_birth = None
                if customer_data.get('date_of_birth'):
                    try:
                        date_of_birth = datetime.strptime(
                            customer_data['date_of_birth'], '%Y-%m-%d'
                        ).date()
                    except ValueError:
                        pass
                
                created_at = None
                if customer_data.get('created_at'):
                    try:
                        created_at = datetime.fromisoformat(
                            customer_data['created_at'].replace('Z', '+00:00')
                        )
                    except (ValueError, AttributeError):
                        created_at = datetime.utcnow()
                else:
                    created_at = datetime.utcnow()
                
                # Check if customer exists
                existing_customer = db.query(Customer).filter(
                    Customer.customer_id == customer_data.get('customer_id')
                ).first()
                
                if existing_customer:
                    # Update existing customer
                    existing_customer.first_name = customer_data.get('first_name')
                    existing_customer.last_name = customer_data.get('last_name')
                    existing_customer.email = customer_data.get('email')
                    existing_customer.phone = customer_data.get('phone')
                    existing_customer.address = customer_data.get('address')
                    existing_customer.date_of_birth = date_of_birth
                    existing_customer.account_balance = customer_data.get('account_balance')
                    existing_customer.created_at = created_at
                else:
                    # Create new customer
                    new_customer = Customer(
                        customer_id=customer_data.get('customer_id'),
                        first_name=customer_data.get('first_name'),
                        last_name=customer_data.get('last_name'),
                        email=customer_data.get('email'),
                        phone=customer_data.get('phone'),
                        address=customer_data.get('address'),
                        date_of_birth=date_of_birth,
                        account_balance=customer_data.get('account_balance'),
                        created_at=created_at
                    )
                    db.add(new_customer)
                
                processed += 1
            
            db.commit()
            logger.info(f"Successfully upserted {processed} customers")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error during upsert: {e}")
            raise
        
        return processed

# Create singleton instance
ingestion_service = IngestionService()
