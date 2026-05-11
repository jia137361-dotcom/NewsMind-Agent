@echo off
chcp 65001 >nul
echo ========================================
echo    数据库导入工具
echo ========================================
echo.

echo 请将需要导入的 .sql 文件放到当前目录
echo.
echo 1. news_app_full_backup.sql - 完整备份
echo 2. news_data.sql - 新闻数据
echo 3. category_data.sql - 分类数据
echo.

set /p filename="请输入要导入的文件名（含扩展名）: "

echo.
echo 正在导入 %filename%，请稍候...
echo.

mysql -u root -p123456 news_app < "%filename%"

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo    导入成功！
    echo ========================================
) else (
    echo.
    echo ========================================
    echo    导入失败，请检查文件是否存在
    echo ========================================
)

echo.
pause
