from flask import Flask, request, jsonify
import json
import os
from datetime import datetime

app = Flask(__name__)

# Load customer data from JSON file
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data', 'customers.json')
def load_customers():
    """Load customers from JSON file"""
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
@app.route("/")
def home():
    return "<h1>Home Page</h1><p>Welcome to the API!</p>"

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'mock-server',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

@app.route('/api/customers', methods=['GET'])
def get_customers():
    """Get paginated list of customers"""
    customers = load_customers()
    
    # Get pagination parameters
    page = request.args.get('page', default=1, type=int)
    limit = request.args.get('limit', default=10, type=int)
    
    # Validate pagination parameters
    if page < 1:
        page = 1
    if limit < 1 or limit > 100:
        limit = 10
    
    # Calculate pagination
    total = len(customers)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    
    paginated_customers = customers[start_idx:end_idx]
    
    return jsonify({
        'data': paginated_customers,
        'total': total,
        'page': page,
        'limit': limit,
        'pages': (total + limit - 1) // limit
    }), 200

@app.route('/api/customers/<customer_id>', methods=['GET'])
def get_customer(customer_id):
    """Get single customer by ID"""
    customers = load_customers()
    
    customer = next((c for c in customers if c['customer_id'] == customer_id), None)
    
    if not customer:
        return jsonify({
            'error': f'Customer with ID {customer_id} not found'
        }), 404
    
    return jsonify(customer), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
