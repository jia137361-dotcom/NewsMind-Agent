@echo off
chcp 65001 >nul
echo ========================================
echo    数据库导出工具
echo ========================================
echo.

echo 正在导出数据库，请稍候...
echo.

REM 使用 mysqldump 导出完整数据库
mysqldump -u root -p123456 news_app > news_app_full_backup.sql

if %errorlevel% equ 0 (
    echo ✓ 完整数据库备份成功: news_app_full_backup.sql
) else (
    echo ✗ 备份失败，请检查数据库连接
)

REM 导出新闻表结构
mysqldump -u root -p123456 news_app news --no-data > news_structure.sql

if %errorlevel% equ 0 (
    echo ✓ 新闻表结构导出成功: news_structure.sql
)

REM 导出新闻数据（不含结构）
mysqldump -u root -p123456 news_app news --no-create-info > news_data.sql

if %errorlevel% equ 0 (
    echo ✓ 新闻数据导出成功: news_data.sql
)

REM 导出分类数据
mysqldump -u root -p123456 news_app news_category --no-create-info > category_data.sql

if %errorlevel% equ 0 (
    echo ✓ 分类数据导出成功: category_data.sql
)

echo.
echo ========================================
echo    导出完成！
echo ========================================
echo.
echo 生成的文件：
echo   1. news_app_full_backup.sql - 完整数据库备份
echo   2. news_structure.sql - 新闻表结构
echo   3. news_data.sql - 新闻数据
echo   4. category_data.sql - 分类数据
echo.
pause
