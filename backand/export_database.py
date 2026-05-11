#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库导出脚本
用于导出新闻数据和分类数据
"""

import pymysql
import json
from datetime import datetime

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '123456',
    'database': 'news_app',
    'charset': 'utf8mb4'
}

def export_news_to_sql():
    """导出新闻数据为SQL INSERT语句"""
    connection = pymysql.connect(**DB_CONFIG)

    try:
        with connection.cursor() as cursor:
            # 查询新闻数据
            cursor.execute("""
                SELECT id, title, description, content, image, author,
                       category_id, views, publish_time, created_at, updated_at
                FROM news
                ORDER BY id
            """)
            news_data = cursor.fetchall()

            # 查询分类数据
            cursor.execute("SELECT id, name, sort_order FROM news_category ORDER BY id")
            category_data = cursor.fetchall()

        # 生成 SQL 文件
        with open('news_export.sql', 'w', encoding='utf-8') as f:
            f.write("-- 新闻数据库导出\n")
            f.write(f"-- 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            # 写入分类数据
            f.write("-- 分类数据\n")
            f.write("INSERT INTO news_category (id, name, sort_order) VALUES\n")
            category_values = []
            for row in category_data:
                category_values.append(f"({row[0]}, '{row[1]}', {row[2]})")
            f.write(',\n'.join(category_values) + ';\n\n')

            # 写入新闻数据
            f.write("-- 新闻数据\n")
            f.write("INSERT INTO news (id, title, description, content, image, author, category_id, views, publish_time, created_at, updated_at) VALUES\n")
            news_values = []
            for row in news_data:
                title = str(row[1]).replace("'", "''")
                description = str(row[2] or '').replace("'", "''") if row[2] else 'NULL'
                content = str(row[3]).replace("'", "''")
                image = f"'{row[4]}'" if row[4] else 'NULL'
                author = f"'{row[5]}'" if row[5] else 'NULL'
                category_id = row[6]
                views = row[7]
                publish_time = row[8].strftime('%Y-%m-%d %H:%M:%S') if row[8] else 'NOW()'
                created_at = row[9].strftime('%Y-%m-%d %H:%M:%S') if row[9] else 'NOW()'
                updated_at = row[10].strftime('%Y-%m-%d %H:%M:%S') if row[10] else 'NOW()'

                if description != 'NULL':
                    description = f"'{description}'"

                news_values.append(
                    f"({row[0]}, '{title}', {description}, '{content}', {image}, {author}, "
                    f"{category_id}, {views}, '{publish_time}', '{created_at}', '{updated_at}')"
                )

            f.write(',\n'.join(news_values) + ';\n')

        print(f"成功导出 {len(news_data)} 条新闻数据")
        print(f"成功导出 {len(category_data)} 条分类数据")
        print("导出文件: news_export.sql")

    finally:
        connection.close()

def export_news_to_json():
    """导出新闻数据为JSON格式"""
    connection = pymysql.connect(**DB_CONFIG)

    try:
        with connection.cursor(pymysql.cursors.DictCursor) as cursor:
            # 查询新闻数据
            cursor.execute("""
                SELECT n.*, c.name as category_name
                FROM news n
                LEFT JOIN news_category c ON n.category_id = c.id
                ORDER BY n.id
            """)
            news_data = cursor.fetchall()

            # 转换日期对象为字符串
            for item in news_data:
                if item['publish_time']:
                    item['publish_time'] = item['publish_time'].strftime('%Y-%m-%d %H:%M:%S')
                if item['created_at']:
                    item['created_at'] = item['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                if item['updated_at']:
                    item['updated_at'] = item['updated_at'].strftime('%Y-%m-%d %H:%M:%S')

        # 写入JSON文件
        with open('news_export.json', 'w', encoding='utf-8') as f:
            json.dump(news_data, f, ensure_ascii=False, indent=2)

        print(f"成功导出 {len(news_data)} 条新闻数据")
        print("导出文件: news_export.json")

    finally:
        connection.close()

def export_statistics():
    """导出统计信息"""
    connection = pymysql.connect(**DB_CONFIG)

    try:
        with connection.cursor() as cursor:
            # 新闻总数
            cursor.execute("SELECT COUNT(*) FROM news")
            news_count = cursor.fetchone()[0]

            # 分类统计
            cursor.execute("""
                SELECT c.name, COUNT(n.id) as news_count
                FROM news_category c
                LEFT JOIN news n ON c.id = n.category_id
                GROUP BY c.id, c.name
                ORDER BY news_count DESC
            """)
            category_stats = cursor.fetchall()

            # 浏览量统计
            cursor.execute("SELECT SUM(views) FROM news")
            total_views = cursor.fetchone()[0] or 0

        # 生成统计报告
        with open('database_statistics.txt', 'w', encoding='utf-8') as f:
            f.write("=" * 50 + "\n")
            f.write("数据库统计报告\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n\n")

            f.write(f"新闻总数: {news_count}\n")
            f.write(f"总浏览量: {total_views}\n\n")

            f.write("分类统计:\n")
            f.write("-" * 30 + "\n")
            for row in category_stats:
                f.write(f"{row[0]}: {row[1]} 条新闻\n")

        print("统计报告已生成")
        print("导出文件: database_statistics.txt")

    finally:
        connection.close()

if __name__ == '__main__':
    print("开始导出数据库...\n")

    export_news_to_sql()
    print()
    export_news_to_json()
    print()
    export_statistics()

    print("\n导出完成！")
