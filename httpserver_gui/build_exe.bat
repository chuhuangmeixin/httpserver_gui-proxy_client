@echo off
chcp 65001 >nul
echo ==========================================
echo   IKEv2 VPN Manager - 打包脚本
echo ==========================================
echo.

cd /d "%~dp0"

echo [1/3] 清理旧的打包文件...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo  完成
echo.

echo [2/3] 开始打包 (单文件模式)...
pyinstaller --noconfirm --onefile --windowed ^
    --name "IKEv2 VPN Manager" ^
    --hidden-import tkinter ^
    --hidden-import tkinter.ttk ^
    --hidden-import tkinter.messagebox ^
    --hidden-import tkinter.filedialog ^
    --hidden-import tkinter.simpledialog ^
    main.py

if %errorlevel% neq 0 (
    echo.
    echo [错误] 打包失败！
    pause
    exit /b 1
)

echo.
echo [3/3] 复制使用说明...
if exist README.md copy /y README.md dist\README.txt >nul
echo  完成
echo.

echo ==========================================
echo   打包完成！
echo ==========================================
echo.
echo  可执行文件位置: dist\IKEv2 VPN Manager.exe
echo.
echo  配置文件将在首次运行时自动生成在程序同目录下的 config 文件夹中
echo.
pause
