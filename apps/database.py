import mysql.connector
from mysql.connector import Error
import os
from datetime import datetime, timedelta

class DatabaseConnection:
    def __init__(self):
        self.config = {
            'host': '45.63.87.86',
            'user': 'dashboard',
            'password': '123@Mahadi',
            'database': 'vision_database',
            'port': 3306
        }
        self.connection = None
    
    def connect(self):
        try:
            self.connection = mysql.connector.connect(**self.config)
            return self.connection
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return None
    
    def disconnect(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def execute_query(self, query, params=None):
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params)
            result = cursor.fetchall()
            cursor.close()
            return result
        except Error as e:
            print(f"Error executing query: {e}")
            return []