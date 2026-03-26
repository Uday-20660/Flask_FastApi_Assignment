from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from database import init_db, SessionLocal
from models.customer import Customer
from services.ingestion import ingestion_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Pipeline Service", version="1.0.0")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    logger.info("Initializing database...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization failed (this is OK if PostgreSQL isn't running yet): {e}")
        logger.info("Service will continue without database - some endpoints may not work")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "pipeline-service",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/api/ingest")
async def ingest_data(db: Session = Depends(get_db)):
    """Fetch all data from Flask and upsert into PostgreSQL"""
    try:
        logger.info("Starting data ingestion...")
        
        # Fetch customers from Flask
        customers = ingestion_service.fetch_all_customers()
        logger.info(f"Fetched {len(customers)} customers from Flask")
        
        # Upsert into database
        records_processed = ingestion_service.upsert_customers(db, customers)
        
        logger.info(f"Successfully ingested {records_processed} customers")
        
        return {
            "status": "success",
            "records_processed": records_processed,
            "message": f"Ingested {records_processed} customer records"
        }
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ingestion failed: {str(e)}"
        )

@app.get("/api/customers")
async def list_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get paginated customer list from database"""
    try:
        # Get total count
        total = db.query(Customer).count()
        
        # Calculate pagination
        skip = (page - 1) * limit
        
        # Get paginated results
        customers = db.query(Customer).offset(skip).limit(limit).all()
        
        # Convert to dict format
        customer_data = []
        for c in customers:
            customer_data.append({
                "customer_id": c.customer_id,
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "phone": c.phone,
                "address": c.address,
                "date_of_birth": c.date_of_birth.isoformat() if c.date_of_birth else None,
                "account_balance": c.account_balance,
                "created_at": c.created_at.isoformat() if c.created_at else None
            })
        
        return {
            "data": customer_data,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit
        }
        
    except Exception as e:
        logger.error(f"Error fetching customers: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching customers: {str(e)}"
        )

@app.get("/api/customers/{customer_id}")
async def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Get single customer by ID"""
    try:
        customer = db.query(Customer).filter(
            Customer.customer_id == customer_id
        ).first()
        
        if not customer:
            raise HTTPException(
                status_code=404,
                detail=f"Customer with ID {customer_id} not found"
            )
        
        return {
            "customer_id": customer.customer_id,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "email": customer.email,
            "phone": customer.phone,
            "address": customer.address,
            "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
            "account_balance": customer.account_balance,
            "created_at": customer.created_at.isoformat() if customer.created_at else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching customer: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching customer: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
