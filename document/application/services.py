import json
from typing import Dict, List, Optional, Tuple
from .database import DatabaseManager

class CustomerService:
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def get_all_customers(self) -> List[dict]:
        """Get all customers with their process assignments"""
        query = """
        SELECT c.*, 
               COUNT(pa.id) as total_processes,
               COUNT(CASE WHEN pa.status = 'completed' THEN 1 END) as completed_processes
        FROM customers c
        LEFT JOIN process_assignments pa ON c.id = pa.customer_id
        GROUP BY c.id, c.name, c.email, c.phone, c.registration_date
        ORDER BY c.registration_date DESC
        """
        return self.db.execute_query(query)
    
    def create_customer(self, name: str, email: str, phone: str) -> int:
        """Create new customer and return customer ID"""
        query = """
        INSERT INTO customers (name, email, phone) 
        VALUES (?, ?, ?)
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute(query, (name, email, phone))
            conn.commit()
            return cursor.lastrowid
    
    def assign_process(self, customer_id: int, process_id: int) -> bool:
        """Assign a process to a customer"""
        query = """
        INSERT OR IGNORE INTO process_assignments (customer_id, process_id) 
        VALUES (?, ?)
        """
        affected = self.db.execute_update(query, (customer_id, process_id))
        return affected > 0

class ProcessService:
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def get_all_processes(self) -> List[dict]:
        """Get all active processes"""
        query = "SELECT * FROM processes WHERE status = 'active' ORDER BY name"
        return self.db.execute_query(query)
    
    def get_process_assignments(self) -> List[dict]:
        """Get all process assignments with customer and process details"""
        query = """
        SELECT 
            pa.id,
            c.name as customer_name,
            p.name as process_name,
            pa.status,
            pa.completion_percentage,
            pa.assignment_date,
            COUNT(ds.id) as documents_submitted,
            COUNT(pdr.id) as documents_required
        FROM process_assignments pa
        JOIN customers c ON pa.customer_id = c.id
        JOIN processes p ON pa.process_id = p.id
        LEFT JOIN document_submissions ds ON pa.customer_id = ds.customer_id 
            AND pa.process_id = ds.process_id
            AND ds.validation_status = 'approved'
        LEFT JOIN process_document_requirements pdr ON pa.process_id = pdr.process_id
            AND pdr.is_mandatory = TRUE
        GROUP BY pa.id, c.name, p.name, pa.status, pa.completion_percentage, pa.assignment_date
        ORDER BY pa.assignment_date DESC
        """
        return self.db.execute_query(query)
    
    def update_completion_percentage(self, assignment_id: int) -> None:
        """Update completion percentage based on submitted documents"""
        # Calculate completion percentage
        query = """
        WITH required_docs AS (
            SELECT COUNT(*) as total
            FROM process_document_requirements pdr
            JOIN process_assignments pa ON pdr.process_id = pa.process_id
            WHERE pa.id = ? AND pdr.is_mandatory = TRUE
        ),
        submitted_docs AS (
            SELECT COUNT(*) as submitted
            FROM document_submissions ds
            JOIN process_assignments pa ON ds.customer_id = pa.customer_id 
                AND ds.process_id = pa.process_id
            WHERE pa.id = ? AND ds.validation_status = 'approved'
        )
        UPDATE process_assignments 
        SET completion_percentage = CASE 
            WHEN (SELECT total FROM required_docs) = 0 THEN 100
            ELSE (SELECT submitted * 100 / total FROM submitted_docs, required_docs)
        END,
        status = CASE 
            WHEN (SELECT submitted FROM submitted_docs) = (SELECT total FROM required_docs) THEN 'completed'
            WHEN (SELECT submitted FROM submitted_docs) > 0 THEN 'in_progress'
            ELSE 'pending'
        END
        WHERE id = ?
        """
        self.db.execute_update(query, (assignment_id, assignment_id, assignment_id))

class DocumentService:
    def __init__(self, db: DatabaseManager):
        self.db = db
    
    def get_document_types(self) -> List[dict]:
        """Get all document types"""
        query = "SELECT * FROM document_types ORDER BY name"
        return self.db.execute_query(query)
    
    def submit_document(self, customer_id: int, process_id: int, 
                       document_type_id: int, file_url: str, 
                       ocr_data: str) -> int:
        """Submit a document with OCR data as JSON string"""
        query = """
        INSERT INTO document_submissions 
        (customer_id, process_id, document_type_id, file_url, ocr_extracted_data, validation_status, upload_date) 
        VALUES (?, ?, ?, ?, ?, 'pending', CURRENT_TIMESTAMP)
        """
        with self.db.get_connection() as conn:
            cursor = conn.execute(query, (
                customer_id, process_id, document_type_id, 
                file_url, ocr_data
            ))
            conn.commit()
            return cursor.lastrowid
    
    def get_customer_documents(self, customer_id: int, process_id: int) -> List[dict]:
        """Get documents submitted by customer for a process"""
        query = """
        SELECT ds.*, dt.name as document_type_name
        FROM document_submissions ds
        JOIN document_types dt ON ds.document_type_id = dt.id
        WHERE ds.customer_id = ? AND ds.process_id = ?
        ORDER BY ds.upload_date DESC
        """
        rows = self.db.execute_query(query, (customer_id, process_id))
        
        documents = []
        for row in rows:
            doc = dict(row)
            # Parse OCR data safely
            if doc.get("ocr_extracted_data"):
                try:
                    doc["ocr_data_parsed"] = json.loads(doc["ocr_extracted_data"])
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"Error parsing OCR data for document {doc.get('id', 'unknown')}: {e}")
                    doc["ocr_data_parsed"] = {}
            else:
                doc["ocr_data_parsed"] = {}
            documents.append(doc)
        return documents
    
    def get_documents(self) -> List[dict]:
        """Get all submitted documents with customer & process details"""
        query = """
        SELECT ds.*, 
               c.name AS customer_name, 
               p.name AS process_name, 
               dt.name AS document_type_name
        FROM document_submissions ds
        JOIN customers c ON ds.customer_id = c.id
        JOIN processes p ON ds.process_id = p.id
        JOIN document_types dt ON ds.document_type_id = dt.id
        ORDER BY ds.upload_date DESC
        """
        rows = self.db.execute_query(query)
        
        documents = []
        for row in rows:
            doc = dict(row)
            # Parse OCR data safely with error handling
            ocr_data_raw = doc.get("ocr_extracted_data")
            print(f"Debug - Document {doc.get('id', 'unknown')} OCR data: {ocr_data_raw}")
            print(f"Debug - OCR data type: {type(ocr_data_raw)}")
            
            if ocr_data_raw:
                try:
                    if isinstance(ocr_data_raw, str):
                        doc["ocr_data_parsed"] = json.loads(ocr_data_raw)
                    elif isinstance(ocr_data_raw, dict):
                        doc["ocr_data_parsed"] = ocr_data_raw
                    else:
                        doc["ocr_data_parsed"] = {}
                    print(f"Debug - Parsed OCR data: {doc['ocr_data_parsed']}")
                except (json.JSONDecodeError, TypeError) as e:
                    print(f"Error parsing OCR data for document {doc.get('id', 'unknown')}: {e}")
                    print(f"Raw data was: {repr(ocr_data_raw)}")
                    doc["ocr_data_parsed"] = {}
            else:
                doc["ocr_data_parsed"] = {}
            documents.append(doc)
        return documents