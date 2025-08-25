import sqlite3
import sqlite3
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import os
from werkzeug.utils import secure_filename

from typing import Dict, List, Optional, Tuple

class DatabaseManager:
    def __init__(self, db_path, schema, sample_data):
        self.db_path = db_path
        self.init_database(schema, sample_data)

    def init_database(self, schema, sample_data):
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(schema)       # create tables
            conn.executescript(sample_data)  # insert sample data
            conn.commit()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute_query(self, query: str, params: tuple = ()):
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def execute_update(self, query: str, params: tuple = ()):
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            conn.commit()
            return cursor.rowcount
