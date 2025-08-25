from .database import DatabaseManager
import sqlite3
import openai
from typing import Dict, List, Optional, Tuple
import re
from .services import CustomerService, ProcessService, DocumentService
class NLQueryProcessor:
    def __init__(self, db: DatabaseManager, openai_api_key: str = None):
        self.db = db
        self.openai_api_key = openai_api_key
        if openai_api_key:
            openai.api_key = "Open_api_key"
    
    def get_schema_description(self) -> str:
        """Get database schema description for LLM"""
        return """
        Database Schema:
        - customers (id, name, email, phone, registration_date)
        - processes (id, name, description, status, created_at)
        - document_types (id, name, description, required_fields, created_at)
        - process_assignments (id, customer_id, process_id, assignment_date, status, completion_percentage)
        - document_submissions (id, customer_id, process_id, document_type_id, file_url, upload_date, ocr_extracted_data, validation_status)
        - process_document_requirements (id, process_id, document_type_id, is_mandatory)
        """
    
    def rule_based_query(self, query: str) -> Optional[str]:
        """Rule-based query conversion for common patterns"""
        query = query.lower().strip()
        
        patterns = {
            r'show all customers?': "SELECT * FROM customers ORDER BY registration_date DESC",
            r'list all pending processes?': "SELECT * FROM process_assignments WHERE status = 'pending'",
            r'how many documents has (.+) submitted\??': lambda m: f"SELECT COUNT(*) as document_count FROM document_submissions ds JOIN customers c ON ds.customer_id = c.id WHERE c.name LIKE '%{m.group(1)}%'",
            r'which process has the most documents\??': """
                SELECT p.name, COUNT(ds.id) as document_count 
                FROM processes p 
                JOIN document_submissions ds ON p.id = ds.process_id 
                GROUP BY p.id, p.name 
                ORDER BY document_count DESC 
                LIMIT 1
            """,
            r'which customers are assigned to (.+)\??': lambda m: f"""
                SELECT c.name 
                FROM customers c 
                JOIN process_assignments pa ON c.id = pa.customer_id 
                JOIN processes p ON pa.process_id = p.id 
                WHERE p.name LIKE '%{m.group(1)}%'
            """,
            r'show completed processes?': "SELECT * FROM process_assignments WHERE status = 'completed'",
            r'list customers with (.+) status': lambda m: f"SELECT c.*, pa.status FROM customers c JOIN process_assignments pa ON c.id = pa.customer_id WHERE pa.status = '{m.group(1)}'",
            r'count documents by type': """
                SELECT dt.name, COUNT(ds.id) as count 
                FROM document_types dt 
                LEFT JOIN document_submissions ds ON dt.id = ds.document_type_id 
                GROUP BY dt.id, dt.name 
                ORDER BY count DESC
            """,
        }
        
        for pattern, sql in patterns.items():
            match = re.search(pattern, query)
            if match:
                if callable(sql):
                    return sql(match)
                return sql
        
        return None
    
    def llm_query(self, query: str) -> Optional[str]:
        """Use LLM to convert natural language to SQL"""
        if not self.openai_api_key:
            return None
        
        try:
            prompt = f"""
            Convert the following natural language query to SQL.
            
            {self.get_schema_description()}
            
            Query: {query}
            
            Return only the SQL query, no explanation.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.1
            )
            
            sql = response.choices[0].message.content.strip()
            # Basic SQL injection prevention
            if any(word in sql.lower() for word in ['drop', 'delete', 'update', 'insert', 'alter']):
                return None
            
            return sql
        except Exception as e:
            print(f"LLM Query Error: {e}")
            return None
    
    def process_query(self, query: str) -> Tuple[Optional[str], List[dict], Optional[str]]:
        """Process natural language query and return SQL, results, and error"""
        try:
            # Try rule-based first
            sql = self.rule_based_query(query)
            
            # If no rule-based match, try LLM
            if not sql:
                sql = self.llm_query(query)
            
            if not sql:
                return None, [], "Could not convert query to SQL"
            
            # Execute query
            results = self.db.execute_query(sql)
            return sql, results, None
            
        except Exception as e:
            return sql, [], str(e)

