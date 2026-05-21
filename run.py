#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地资料管理助手启动脚本
"""

import sys
import subprocess
import importlib

def install_package(package):
    """安装Python包"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        return True
    except subprocess.CalledProcessError:
        return False

def check_and_install_dependencies():
    """检查并安装依赖"""
    required_packages = {
        'requests': 'requests',
        'psutil': 'psutil',
        'docx': 'python-docx',
        'openpyxl': 'openpyxl',
        'xlrd': 'xlrd',
        'PyPDF2': 'PyPDF2'
    }
    
    missing_packages = []
    
    print("正在检查依赖包...")
    for module_name, package_name in required_packages.items():
        try:
            importlib.import_module(module_name)
            print(f"✓ {module_name} 已安装")
        except ImportError:
            missing_packages.append(package_name)
            print(f"✗ {module_name} 未安装")
    
    if missing_packages:
        print(f"\n正在安装缺失的包: {', '.join(missing_packages)}")
        for package in missing_packages:
            print(f"正在安装 {package}...")
            if install_package(package):
                print(f"✓ {package} 安装成功")
            else:
                print(f"✗ {package} 安装失败")
                if package in ['python-docx', 'openpyxl', 'PyPDF2']:
                    print(f"  注意：{package} 安装失败不影响主要功能，但无法搜索对应格式文件的内容")
    
    print("\n依赖检查完成！")

def main():
    """主函数"""
    print("=" * 50)
    print("本地资料管理助手")
    print("=" * 50)
    print()
    
    # 检查依赖
    check_and_install_dependencies()
    
    # 启动主程序
    try:
        from local_file_manager import main as start_app
        print("\n正在启动程序...")
        start_app()
    except ImportError as e:
        print(f"启动失败：{e}")
        print("请确保 local_file_manager.py 和 offline_engine.py 在同一目录下")
    except Exception as e:
        print(f"程序运行出错：{e}")

if __name__ == "__main__":
    main()
