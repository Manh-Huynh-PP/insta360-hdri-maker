import sys
import os

# Add core to sys.path if running from project root
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from gui.app_window import AppWindow

def main():
    app = AppWindow()
    app.mainloop()

if __name__ == "__main__":
    main()
