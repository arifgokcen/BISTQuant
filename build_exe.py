"""
BIST Quant Trader - EXE Builder Script
Run this script to create the Windows executable
"""

import subprocess
import sys
import os

def install_requirements():
    """Install required packages"""
    print("Gerekli paketler yükleniyor...")
    subprocess.run([
        sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
    ], check=True)
    subprocess.run([
        sys.executable, '-m', 'pip', 'install', 'pyinstaller'
    ], check=True)

def build_exe():
    """Build the executable"""
    print("\nEXE oluşturuluyor...")

    # PyInstaller command
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--name=BISTQuantTrader',
        '--onefile',
        '--windowed',
        '--add-data=templates;templates',
        '--hidden-import=flask',
        '--hidden-import=yfinance',
        '--hidden-import=pandas',
        '--hidden-import=openpyxl',
        '--hidden-import=requests',
        '--hidden-import=database',
        '--hidden-import=scanner',
        '--hidden-import=strategies',
        '--hidden-import=config',
        '--hidden-import=app',
        '--icon=icon.ico' if os.path.exists('icon.ico') else '',
        'run.py'
    ]

    # Remove empty args
    cmd = [c for c in cmd if c]

    subprocess.run(cmd, check=True)

    print("\n" + "="*50)
    print("  EXE başarıyla oluşturuldu!")
    print("  Konum: dist/BISTQuantTrader.exe")
    print("="*50)

def main():
    print("="*50)
    print("  BIST Quant Trader - EXE Builder")
    print("="*50)

    try:
        install_requirements()
        build_exe()
    except subprocess.CalledProcessError as e:
        print(f"\nHata oluştu: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nBeklenmeyen hata: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
