"""
Hidden Console Application with Global Hotkey Support
Runs in background (window hidden) and toggles visibility with Ctrl+Space
Press Escape to hide the window

Requirements:
    pip install keyboard pynput pywin32

For Windows 10/11 users:
    python -m pip install --upgrade pywin32
    python -m Scripts/pywin32_postinstall.py -install (if needed)
"""

import sys
import os
import ctypes
import threading
import time
import keyboard
from win32gui import GetForegroundWindow, ShowWindow, FindWindowEx, EnumWindows, GetWindowText
from win32con import SW_HIDE, SW_SHOW
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hidden_app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class HiddenConsoleApp:
    """
    A Windows console application that runs hidden and can be toggled visible/hidden
    using global hotkeys.
    """
    
    def __init__(self):
        self.window_handle = None
        self.is_visible = False
        self.running = True
        self.main_thread_id = None
        
        # Get the window handle of the current console
        self._get_console_window()
        
        logger.info("Application initialized")
        logger.info(f"Console window handle: {self.window_handle}")
    
    def _get_console_window(self):
        """Get the handle of the current console window"""
        # For console applications, we can use ctypes to get the window handle
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        GetConsoleWindow = kernel32.GetConsoleWindow
        GetConsoleWindow.restype = ctypes.c_void_p
        
        self.window_handle = GetConsoleWindow()
        
        if not self.window_handle:
            logger.warning("Could not get console window handle")
    
    def hide_window(self):
        """Hide the console window"""
        try:
            if self.window_handle:
                ShowWindow(self.window_handle, SW_HIDE)
                self.is_visible = False
                logger.info("Window hidden")
        except Exception as e:
            logger.error(f"Error hiding window: {e}")
    
    def show_window(self):
        """Show and focus the console window"""
        try:
            if self.window_handle:
                ShowWindow(self.window_handle, SW_SHOW)
                self.is_visible = True
                logger.info("Window shown")
                # Bring window to foreground
                os.system(f'powershell -Command "[void][System.Reflection.Assembly]::LoadWithPartialName(\'System.Windows.Forms\'); '
                         f'[System.Windows.Forms.Application]::EnableVisualStyles(); '
                         f'[System.Windows.Forms.MessageBox]::Show("App is now visible", "Alert", '
                         f'[System.Windows.Forms.MessageBoxButtons]::OK, [System.Windows.Forms.MessageBoxIcon]::Information)" 2>$null')
        except Exception as e:
            logger.error(f"Error showing window: {e}")
    
    def toggle_window(self):
        """Toggle window visibility"""
        if self.is_visible:
            self.hide_window()
        else:
            self.show_window()
    
    def setup_hotkeys(self):
        """Setup global hotkey listeners"""
        try:
            # Ctrl+Space to toggle visibility
            keyboard.add_hotkey('ctrl+space', self.toggle_window)
            logger.info("Hotkey Ctrl+Space registered for toggle")
            
            # Escape to hide window
            keyboard.add_hotkey('escape', self.hide_window)
            logger.info("Hotkey Escape registered for hide")
            
            # Ctrl+Alt+Q to quit application
            keyboard.add_hotkey('ctrl+alt+q', self.quit_app)
            logger.info("Hotkey Ctrl+Alt+Q registered for quit")
            
        except Exception as e:
            logger.error(f"Error setting up hotkeys: {e}")
    
    def quit_app(self):
        """Quit the application"""
        logger.info("Quit command received")
        self.running = False
    
    def main_loop(self):
        """Main application loop"""
        logger.info("="*50)
        logger.info("Hidden Console App Started")
        logger.info("="*50)
        logger.info("Hotkeys:")
        logger.info("  Ctrl+Space  - Toggle window visibility")
        logger.info("  Escape      - Hide window")
        logger.info("  Ctrl+Alt+Q  - Quit application")
        logger.info("="*50)
        
        # Initially hide the window
        self.hide_window()
        
        # Setup hotkeys
        self.setup_hotkeys()
        
        # Keep the application running
        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received")
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup before exit"""
        logger.info("Cleaning up...")
        self.running = False
        try:
            keyboard.remove_all_hotkeys()
        except:
            pass
        logger.info("Application ended")
    
    def run(self):
        """Run the application"""
        self.main_loop()


def run_as_hidden():
    """Run the application as a hidden background process"""
    app = HiddenConsoleApp()
    app.run()


if __name__ == '__main__':
    # Check if running as script or frozen executable
    if getattr(sys, 'frozen', False):
        # Running as frozen executable (PyInstaller)
        root_dir = sys._MEIPASS
    else:
        root_dir = os.path.dirname(os.path.abspath(__file__))
    
    try:
        run_as_hidden()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
