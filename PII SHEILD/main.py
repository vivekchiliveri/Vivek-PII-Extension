"""
PII Shield v4.0 - Unified Main Entry Point
Runs BOTH Tkinter GUI AND Flask API Server
"""

import sys
import os
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    try:
        print("=" * 70)
        print("🛡️  PII SHIELD v4.0 - UNIFIED LAUNCHER")
        print("=" * 70)
        print("\nStarting:")
        print("  1. Tkinter Desktop GUI")
        print("  2. Flask API Server (for Chrome Extension)")
        print("=" * 70 + "\n")
        
        # Import required modules
        import tkinter as tk
        from flask import Flask
        
        try:
            from gui_tkinter import ModernPIIDetectorGUI
        except ImportError:
            from gui import ModernPIIDetectorGUI
        
        from api_server import app, initialize_model
        
        print("[MAIN] ✓ Imports successful")
        
        # Initialize model for API
        print("\n[MAIN] Initializing model for API...")
        if not initialize_model():
            print("[MAIN] ⚠️  Model failed to load!")
            response = input("Continue anyway? (y/n): ")
            if response.lower() != 'y':
                return
        
        # Start Flask API in background thread
        def run_flask():
            print("\n[FLASK] Starting API server on http://localhost:5001")
            print("[FLASK] Chrome Extension will connect to this")
            app.run(host='127.0.0.1', port=5001, debug=False, use_reloader=False)
        
        flask_thread = threading.Thread(target=run_flask, daemon=True)
        flask_thread.start()
        
        print("[MAIN] ✓ API server started in background")
        
        # Wait a moment for Flask to start
        import time
        time.sleep(1)
        
        # Start Tkinter GUI (this blocks until window closes)
        print("\n[MAIN] Starting Desktop GUI...")
        root = tk.Tk()
        app_gui = ModernPIIDetectorGUI(root)
        
        print("[MAIN] ✓ GUI initialized")
        print("\n" + "=" * 70)
        print("✅ BOTH SERVICES RUNNING:")
        print("   • Desktop GUI: Active window")
        print("   • API Server: http://localhost:5001")
        print("   • Chrome Extension: Can now connect")
        print("=" * 70 + "\n")
        
        # Run GUI main loop (blocks here)
        root.mainloop()
        
        print("\n[MAIN] GUI closed, shutting down...")
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("\nMake sure you have:")
        print("  • gui_tkinter.py (or gui.py)")
        print("  • model_handler.py")
        print("  • api_server.py")
        print("\nInstall required packages:")
        print("  pip install torch gliner flask flask-cors")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()