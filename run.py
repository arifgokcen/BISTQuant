"""
BIST Quant Trader - Main Entry Point
Launches the Flask web server and opens the browser
"""

import webbrowser
import threading
import time
import sys
import os
import ssl

# Fix SSL certificate errors on Windows (especially with Turkish characters in username)
try:
    import certifi
    # Try to find certifi's certificate file
    cert_path = certifi.where()
    os.environ['SSL_CERT_FILE'] = cert_path
    os.environ['REQUESTS_CA_BUNDLE'] = cert_path
except ImportError:
    pass

# Alternative fix: disable SSL verification for yfinance (less secure but works)
try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except ImportError:
    pass

# Add the current directory to the path
if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    application_path = os.path.dirname(sys.executable)
else:
    # Running as script
    application_path = os.path.dirname(os.path.abspath(__file__))

os.chdir(application_path)
sys.path.insert(0, application_path)

# Now import our modules
import database as db
from app import run_app

def open_browser(port):
    """Open browser after a short delay"""
    time.sleep(1.5)
    url = f'http://localhost:{port}'
    print(f"\n{'='*50}")
    print(f"  🚀 BIST Quant Trader v15.0")
    print(f"  📍 Tarayıcınızda açılıyor: {url}")
    print(f"{'='*50}")
    print("\n  ⏹️  Kapatmak için CTRL+C tuşlarına basın.\n")
    webbrowser.open(url)

def main():
    # Initialize database
    print("Veritabanı hazırlanıyor...")
    db.init_database()

    # Port
    port = 5050

    # Start browser in separate thread
    browser_thread = threading.Thread(target=open_browser, args=(port,))
    browser_thread.daemon = True
    browser_thread.start()

    # Run Flask app
    print(f"Sunucu başlatılıyor (port {port})...")
    try:
        run_app(host='0.0.0.0', port=port, debug=False)
    except KeyboardInterrupt:
        print("\nProgram kapatılıyor...")
        sys.exit(0)

if __name__ == '__main__':
    main()
