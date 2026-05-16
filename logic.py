# logic.py
import sqlite3
from config import DB_PATH

class CommandDatabase:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
    
    def _get_connection(self):
        
        """Создает подключение к базе данных"""
        return sqlite3.connect(self.db_path)
    
    def check_database_structure(self):
        """Проверяет структуру базы данных"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Получаем информацию о таблицах
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        if not tables:
            conn.close()
            return False, "В базе данных нет таблиц"
        
        # Проверяем структуру первой таблицы
        table_name = tables[0][0]
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        
        conn.close()
        return True, f"Таблица: {table_name}, колонок: {len(columns)}"
    
    def search_by_command(self, command_text):
        """
        Поиск описания по команде
        Возвращает список команд, похожих на запрос
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Поиск по частичному совпадению в команде
        cursor.execute('''
            SELECT category, command, description 
            FROM python_commands 
            WHERE command LIKE ? 
            ORDER BY category, command
            LIMIT 30
        ''', (f'%{command_text}%',))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def search_by_description(self, description_text):
        """
        Поиск команд по описанию
        Возвращает список команд, подходящих под описание
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Поиск по описанию
        cursor.execute('''
            SELECT category, command, description 
            FROM python_commands 
            WHERE description LIKE ? 
            ORDER BY category, command
            LIMIT 30
        ''', (f'%{description_text}%',))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def get_all_categories(self):
        """Возвращает все доступные категории"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT DISTINCT category FROM python_commands ORDER BY category')
        categories = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        
        return categories
    
    def get_commands_by_category(self, category):
        """Возвращает все команды из указанной категории"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT command, description 
            FROM python_commands 
            WHERE category = ? 
            ORDER BY command
            LIMIT 50
        ''', (category,))
        
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def get_random_command(self):
        """Возвращает случайную команду"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT category, command, description 
            FROM python_commands 
            ORDER BY RANDOM() 
            LIMIT 1
        ''')
        
        result = cursor.fetchone()
        conn.close()
        
        return result
    
    def get_total_commands(self):
        """Возвращает общее количество команд"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM python_commands')
        count = cursor.fetchone()[0]
        
        conn.close()
        
        return count

# Создаем экземпляр базы данных
db = CommandDatabase()