#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库导入脚本
"""

import pymysql
import sys

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'charset': 'utf8mb4'
}

def import_sql_file(filename):
    """导入 SQL 文件"""
    connection = pymysql.connect(**DB_CONFIG)

    try:
        with connection.cursor() as cursor:
            # 读取 SQL 文件
            with open(filename, 'r', encoding='utf-8') as f:
                sql_content = f.read()

            # 分割 SQL 语句并执行
            sql_statements = sql_content.split(';')

            executed = 0
            errors = 0

            for statement in sql_statements:
                statement = statement.strip()
                if statement and not statement.startswith('--'):
                    try:
                        cursor.execute(statement)
                        executed += 1
                    except Exception as e:
                        # 忽略一些无关紧要的错误（如表已存在）
                        if 'Duplicate' not in str(e) and 'already exists' not in str(e):
                            print(f"执行失败: {str(e)[:50]}")
                            errors += 1

            connection.commit()
            print(f"导入完成: 成功执行 {executed} 条语句")
            if errors > 0:
                print(f"忽略 {errors} 个错误（可能是重复数据）")

    finally:
        connection.close()

def import_full_backup():
    """导入完整备份"""
    print("=" * 50)
    print("数据库导入工具")
    print("=" * 50)
    print()
    print("1. 导入完整备份 (news_app_full_backup.sql)")
    print("2. 导入新闻数据 (news_data.sql)")
    print("3. 导入分类数据 (category_data.sql)")
    print("4. 退出")
    print()

    choice = input("请选择 (1-4): ")

    if choice == '1':
        import_sql_file('news_app_full_backup.sql')
    elif choice == '2':
        import_sql_file('news_data.sql')
    elif choice == '3':
        import_sql_file('category_data.sql')
    elif choice == '4':
        print("退出")
    else:
        print("无效选择")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        # 命令行参数：python import_database.py filename.sql
        import_sql_file(sys.argv[1])
    else:
        # 交互式导入
        import_full_backup()
