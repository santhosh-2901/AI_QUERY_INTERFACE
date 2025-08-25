from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import os
from .database import DatabaseManager
from .services import CustomerService, ProcessService, DocumentService  # adjust if needed
from .config import Config
from .nl_query import NLQueryProcessor
import json
from werkzeug.utils import secure_filename

# Load schema & sample data
with open("C:/Users/santh/Downloads/document/database/schema.sql") as f:
    schema = f.read()
with open("C:/Users/santh/Downloads/document/database/sample_data.sql") as f:
    sample_data = f.read()
app = Flask(__name__)
app.config.from_object(Config)

db = DatabaseManager(app.config['DATABASE'], schema, sample_data)
customer_service = CustomerService(db)
process_service = ProcessService(db)
document_service = DocumentService(db)
nl_processor = NLQueryProcessor(db, os.getenv('OPENAI_API_KEY'))
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/customers')
def customers():
    customers_data = customer_service.get_all_customers()
    processes = process_service.get_all_processes()
    return render_template('customers.html', customers=customers_data, processes=processes)

@app.route('/customers/create', methods=['POST'])
def create_customer():
    try:
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        process_id = request.form.get('process_id')
        
        customer_id = customer_service.create_customer(name, email, phone)
        
        if process_id:
            customer_service.assign_process(customer_id, int(process_id))
        
        flash(f'Customer {name} created successfully!', 'success')
    except Exception as e:
        flash(f'Error creating customer: {str(e)}', 'error')
    
    return redirect(url_for('customers'))

@app.route('/documents')
def documents():
    customers_data = customer_service.get_all_customers()
    processes = process_service.get_all_processes()
    document_types = document_service.get_document_types()
    documents = document_service.get_documents()   # now includes ocr_data_parsed
    return render_template(
        'documents.html',
        customers=customers_data,
        processes=processes,
        document_types=document_types,
        documents=documents
    )

@app.route('/documents/submit', methods=['POST'])
def submit_document():
    try:
        customer_id = int(request.form['customer_id'])
        process_id = int(request.form['process_id'])
        document_type_id = int(request.form['document_type_id'])
        
        # Handle file upload or URL
        file_url = request.form.get('file_url', '')
        if 'file' in request.files:
            file = request.files['file']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                file_url = f'/uploads/{filename}'
        
        # Get OCR data from form
        ocr_data = {}
        for key, value in request.form.items():
            if key.startswith('ocr_'):
                field_name = key[4:]  # Remove 'ocr_' prefix
                ocr_data[field_name] = value
        
        document_service.submit_document(
            customer_id, process_id, document_type_id, file_url, json.dumps(ocr_data)
        )

        # Update completion percentage
        assignment_query = """
        SELECT id FROM process_assignments 
        WHERE customer_id = ? AND process_id = ?
        """
        assignments = db.execute_query(assignment_query, (customer_id, process_id))
        if assignments:
            process_service.update_completion_percentage(assignments[0]['id'])
        
        flash('Document submitted successfully!', 'success')
    except Exception as e:
        flash(f'Error submitting document: {str(e)}', 'error')
    
    return redirect(url_for('documents'))

@app.route('/dashboard')
def dashboard():
    assignments = process_service.get_process_assignments()
    return render_template('dashboard.html', assignments=assignments)

@app.route('/query')
def query_interface():
    return render_template('query.html')

@app.route('/query/process', methods=['POST'])
def process_query():
    query_text = request.json.get('query', '').strip()
    
    if not query_text:
        return jsonify({'error': 'Query cannot be empty'})
    
    sql, results, error = nl_processor.process_query(query_text)
    
    return jsonify({
        'query': query_text,
        'sql': sql,
        'results': results,
        'error': error,
        'count': len(results) if results else 0
    })

# API Endpoints for frontend
@app.route('/api/customers/<int:customer_id>/processes')
def get_customer_processes(customer_id):
    query = """
    SELECT p.id, p.name, pa.status, pa.completion_percentage
    FROM process_assignments pa
    JOIN processes p ON pa.process_id = p.id
    WHERE pa.customer_id = ?
    """
    processes = db.execute_query(query, (customer_id,))
    return jsonify(processes)

@app.route('/api/document-types/<int:doc_type_id>/fields')
def get_document_fields(doc_type_id):
    query = "SELECT required_fields FROM document_types WHERE id = ?"
    result = db.execute_query(query, (doc_type_id,))
    if result:
        fields = json.loads(result[0]['required_fields'])
        return jsonify({'fields': fields})
    return jsonify({'fields': []})

if __name__ == '__main__':
    app.run(debug=True, port=5000)