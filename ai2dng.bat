@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: AI图像转DNG工具批处理界面
:: 版本 1.0.0

:: 检查 Python 版本
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

:: 检查基础依赖（快速检测 numpy）
python -c "import numpy" >nul 2>&1
if errorlevel 1 (
    echo [提示] 基础依赖未安装，请运行: pip install -r requirements.txt
    echo.
)

echo.
echo ========================================
echo    AI图像转DNG工具 - 简化使用界面
echo ========================================
echo.

:menu
echo 请选择操作模式：
echo.
echo [1] 普通模式（自动生成参数）
echo [2] 专业模式（手动指定参数）
echo [3] 交互模式（逐步引导）
echo [4] 列出可用相机
echo [5] 列出场景预设
echo [6] 运行演示
echo [7] 批量转换
echo [8] 查看帮助
echo [9] 退出
echo.

set /p choice="请输入选择 (1-9): "

if "%choice%"=="1" goto normal_mode
if "%choice%"=="2" goto pro_mode
if "%choice%"=="3" goto interactive_mode
if "%choice%"=="4" goto list_cameras
if "%choice%"=="5" goto list_scenes
if "%choice%"=="6" goto demo_mode
if "%choice%"=="7" goto batch_mode
if "%choice%"=="8" goto help_mode
if "%choice%"=="9" goto exit_program

echo 无效选择，请重新输入
goto menu

:normal_mode
echo.
echo 普通模式：自动生成所有拍摄参数
echo.
set /p input_file="请输入图像文件路径: "
if "%input_file%"=="" (
    echo 未输入文件路径
    goto menu
)

if not exist "%input_file%" (
    echo 文件不存在: %input_file%
    goto menu
)

set /p output_file="请输入输出文件路径（可选，回车使用默认）: "
if "%output_file%"=="" (
    python -m src.cli.main normal "%input_file%"
) else (
    python -m src.cli.main normal "%input_file%" -o "%output_file%"
)

pause
goto menu

:pro_mode
echo.
echo 专业模式：手动指定拍摄参数
echo.
set /p input_file="请输入图像文件路径: "
if "%input_file%"=="" (
    echo 未输入文件路径
    goto menu
)

if not exist "%input_file%" (
    echo 文件不存在: %input_file%
    goto menu
)

echo.
echo 可选参数（留空使用默认值）:
echo.
set /p camera_model="相机型号ID（如 sony_a7iv）: "
set /p focal_length="焦距（mm，如 50）: "
set /p aperture="光圈值（如 1.8）: "
set /p shutter_speed="快门速度（如 1/125）: "
set /p iso_value="ISO感光度（如 100）: "
set /p output_file="输出文件路径（可选）: "

set args="%input_file%"
if not "%output_file%"=="" set args=%args% -o "%output_file%"
if not "%camera_model%"=="" set args=%args% --camera "%camera_model%"
if not "%focal_length%"=="" set args=%args% --focal-length %focal_length%
if not "%aperture%"=="" set args=%args% --aperture %aperture%
if not "%shutter_speed%"=="" set args=%args% --shutter-speed "%shutter_speed%"
if not "%iso_value%"=="" set args=%args% --iso %iso_value%

echo.
echo 执行命令: python -m src.cli.main pro %args%
python -m src.cli.main pro %args%

pause
goto menu

:interactive_mode
echo.
echo 交互模式：逐步引导设置参数
echo.
set /p input_file="请输入图像文件路径: "
if "%input_file%"=="" (
    echo 未输入文件路径
    goto menu
)

if not exist "%input_file%" (
    echo 文件不存在: %input_file%
    goto menu
)

set /p output_file="请输入输出文件路径（可选）: "

if "%output_file%"=="" (
    python -m src.cli.main interactive "%input_file%"
) else (
    python -m src.cli.main interactive "%input_file%" -o "%output_file%"
)

pause
goto menu

:list_cameras
echo.
echo 可用相机列表：
echo.
python -m src.cli.main list-cameras
pause
goto menu

:list_scenes
echo.
echo 可用场景预设：
echo.
python -m src.cli.main list-scenes
pause
goto menu

:demo_mode
echo.
echo 运行演示...
echo.
python demo.py
pause
goto menu

:batch_mode
echo.
echo 批量转换模式
echo.
set /p input_dir="请输入图像目录路径: "
if "%input_dir%"=="" (
    echo 未输入目录路径
    goto menu
)

if not exist "%input_dir%" (
    echo 目录不存在: %input_dir%
    goto menu
)

set /p output_dir="请输入输出目录路径（可选，回车使用默认）: "

if "%output_dir%"=="" (
    python -m src.cli.main normal "%input_dir%"
) else (
    python -m src.cli.main normal "%input_dir%" -o "%output_dir%"
)

pause
goto menu

:help_mode
echo.
echo ========================================
echo                    帮助信息
echo ========================================
echo.
echo 普通模式（推荐初学者）:
echo   自动分析图像并生成合理的拍摄参数
echo   只需提供输入图像文件
echo.
echo 专业模式（摄影爱好者）:
echo   可以手动指定相机型号、焦距、光圈等参数
echo   适合对摄影参数有特定要求的用户
echo.
echo 交互模式:
echo   逐步引导设置所有参数
echo   适合不确定如何设置参数的用户
echo.
echo 其他功能:
echo   - 列出可用相机：查看支持的相机型号
echo   - 列出场景预设：查看可用的拍摄场景
echo   - 批量转换：处理整个目录的图像文件
echo   - 运行演示：查看工具功能演示
echo.
echo 使用说明:
echo   1. 确保已安装Python 3.8+
echo   2. 安装依赖: pip install -r requirements.txt
echo   3. 运行本批处理文件选择操作模式
echo.
pause
goto menu

:exit_program
echo.
echo 感谢使用AI图像转DNG工具！
echo.
pause
exit /b 0