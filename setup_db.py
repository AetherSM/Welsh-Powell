import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

def setup_database():
    try:
        # 尝试连接 MySQL
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", "")
        )
        cursor = conn.cursor()
        
        # 读取 SQL 文件
        with open('db_setup.sql', 'r', encoding='utf-8') as f:
            sql_script = f.read()
            
        # 分割并执行 SQL 命令
        commands = sql_script.split(';')
        for command in commands:
            if command.strip():
                try:
                    cursor.execute(command)
                except Error as e:
                    print(f"Executing command: {command[:50]}... Error: {e}")
                    
        conn.commit()
        print("Database setup successfully!")
        
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    setup_database()
