@echo off
chcp 65001 >nul
echo ==========================================
echo    🎓 校园二手集市 - 安装 & 启动
echo ==========================================
echo.
echo [1/2] 正在安装依赖包...
pip install -r requirements.txt
echo.
echo [2/2] 启动应用...
echo.
echo 打开浏览器访问: http://localhost:8501
echo 按 Ctrl+C 可以停止应用
echo ==========================================
python -m streamlit run app.py --server.port 8501
pause
