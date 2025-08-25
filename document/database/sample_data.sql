
-- Insert Sample Processes
INSERT OR IGNORE INTO processes (name, description, status) VALUES 
('Home Loan Application', 'Complete home loan application process with document verification', 'active'),
('KYC Verification', 'Know Your Customer verification process for account opening', 'active'),
('Personal Loan Application', 'Quick personal loan approval process', 'active');

-- Insert Sample Document Types
INSERT OR IGNORE INTO document_types (name, description, required_fields) VALUES 
('PAN Card', 'Permanent Account Number identity document', '["pan_number", "full_name", "date_of_birth", "father_name"]'),
('Aadhaar Card', 'Unique Identification Authority of India document', '["aadhaar_number", "full_name", "address", "date_of_birth"]'),
('Salary Slip', 'Monthly salary certificate from employer', '["employee_name", "employee_id", "gross_salary", "net_salary", "month_year"]'),
('Bank Statement', 'Bank account statement for last 3 months', '["account_number", "account_holder_name", "bank_name", "balance", "statement_period"]'),
('Property Documents', 'Property ownership and valuation documents', '["property_address", "owner_name", "property_value", "registration_date"]');

-- Insert Sample Customers
INSERT OR IGNORE INTO customers (name, email, phone) VALUES 
('Rajesh Kumar Singh', 'rajesh.singh@email.com', '+91-9876543210'),
('Priya Sharma', 'priya.sharma@email.com', '+91-9876543211'),
('Amit Patel', 'amit.patel@email.com', '+91-9876543212'),
('Sunita Verma', 'sunita.verma@email.com', '+91-9876543213'),
('Vikash Gupta', 'vikash.gupta@email.com', '+91-9876543214');

-- Insert Process Document Requirements
INSERT OR IGNORE INTO process_document_requirements (process_id, document_type_id, is_mandatory) VALUES 
-- Home Loan Requirements
(1, 1, TRUE),  -- PAN Card (mandatory)
(1, 3, TRUE),  -- Salary Slip (mandatory)  
(1, 4, TRUE),  -- Bank Statement (mandatory)
(1, 5, TRUE),  -- Property Documents (mandatory)
-- KYC Requirements
(2, 1, TRUE),  -- PAN Card (mandatory)
(2, 2, TRUE),  -- Aadhaar Card (mandatory)
-- Personal Loan Requirements
(3, 1, TRUE),  -- PAN Card (mandatory)
(3, 3, TRUE),  -- Salary Slip (mandatory)
(3, 4, TRUE); -- Bank Statement (mandatory)

-- Insert Sample Process Assignments
INSERT OR IGNORE INTO process_assignments (customer_id, process_id, status, completion_percentage) VALUES 
(1, 1, 'in_progress', 75),  -- Rajesh - Home Loan
(2, 2, 'completed', 100),   -- Priya - KYC
(3, 3, 'pending', 0),       -- Amit - Personal Loan
(4, 1, 'in_progress', 50),  -- Sunita - Home Loan
(5, 2, 'completed', 100);   -- Vikash - KYC

-- Insert Sample Document Submissions
INSERT OR IGNORE INTO document_submissions (customer_id, process_id, document_type_id, file_url, ocr_extracted_data, validation_status) VALUES 
(1, 1, 1, '/uploads/rajesh_pan.pdf', '{"pan_number": "ABCDE1234F", "full_name": "Rajesh Kumar Singh", "date_of_birth": "1985-05-15"}', 'approved'),
(1, 1, 3, '/uploads/rajesh_salary.pdf', '{"employee_name": "Rajesh Kumar Singh", "gross_salary": "85000", "net_salary": "65000", "month_year": "2024-01"}', 'approved'),
(1, 1, 4, '/uploads/rajesh_bank.pdf', '{"account_number": "1234567890", "account_holder_name": "Rajesh Kumar Singh", "balance": "250000"}', 'pending'),
(2, 2, 1, '/uploads/priya_pan.pdf', '{"pan_number": "FGHIJ5678K", "full_name": "Priya Sharma", "date_of_birth": "1990-08-22"}', 'approved'),
(2, 2, 2, '/uploads/priya_aadhaar.pdf', '{"aadhaar_number": "1234-5678-9012", "full_name": "Priya Sharma", "address": "Mumbai, Maharashtra"}', 'approved');