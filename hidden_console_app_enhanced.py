"""
Enhanced Hidden Console Application with System Tray Integration
Advanced version with tray icon and context menu support

Requirements:
    pip install keyboard pynput pywin32 infi.systray

This is an ADVANCED OPTIONAL version. The basic version (hidden_console_app.py)
is recommended for most use cases.
"""

import sys
import os
import ctypes
import threading
import time
import keyboard
from win32gui import ShowWindow
from win32con import SW_HIDE, SW_SHOW
import logging

# Try to import systray support (optional)
try:
    from infi.systray import SysTrayIcon
    SYSTRAY_AVAILABLE = True
except ImportError:
    SYSTRAY_AVAILABLE = False
    print("Warning: systray module not available. Install with: pip install infi.systray")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hidden_app_enhanced.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EnhancedHiddenApp:
    """
    Enhanced hidden console app with optional system tray integration
    """
    
    def __init__(self):
        self.window_handle = None
        self.is_visible = False
        self.running = True
        self.tray_icon = None
        
        self._get_console_window()
        logger.info("Enhanced app initialized")
    
    def _get_console_window(self):
        """Get console window handle"""
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        GetConsoleWindow = kernel32.GetConsoleWindow
        GetConsoleWindow.restype = ctypes.c_void_p
        self.window_handle = GetConsoleWindow()
    
    def hide_window(self):
        """Hide console window"""
        try:
            if self.window_handle:
                ShowWindow(self.window_handle, SW_HIDE)
                self.is_visible = False
                logger.info("Window hidden")
        except Exception as e:
            logger.error(f"Error hiding window: {e}")
    
    def show_window(self):
        """Show console window"""
        try:
            if self.window_handle:
                ShowWindow(self.window_handle, SW_SHOW)
                self.is_visible = True
                logger.info("Window shown")
        except Exception as e:
            logger.error(f"Error showing window: {e}")
    
    def toggle_window(self):
        """Toggle visibility"""
        if self.is_visible:
            self.hide_window()
        else:
            self.show_window()
    
    def setup_hotkeys(self):
        """Setup hotkey listeners"""
        keyboard.add_hotkey('ctrl+space', self.toggle_window)
        keyboard.add_hotkey('escape', self.hide_window)
        keyboard.add_hotkey('ctrl+alt+q', self.quit_app)
        logger.info("Hotkeys registered")
    
    def quit_app(self):
        """Quit application"""
        logger.info("Quit requested")
        self.running = False
    
    def setup_tray_icon(self):
        """Setup system tray icon (optional)"""
        if not SYSTRAY_AVAILABLE:
            logger.warning("Systray module not available, skipping tray icon")
            return
        
        try:
            menu_options = (
                ("Show/Hide", None, self.toggle_window),
                ("Hide", None, self.hide_window),
                ("Quit", None, self.quit_app),
            )
            
            # Get path to icon (optional)
            icon_path = os.path.join(os.path.dirname(__file__), 'icon.ico')
            if not os.path.exists(icon_path):
                icon_path = None
            
            self.tray_icon = SysTrayIcon(
                icon_path,
                "Hidden Console App",
                menu_options,
                on_quit=self.quit_app
            )
            self.tray_icon.start()
            logger.info("Systray icon initialized")
        except Exception as e:
            logger.warning(f"Could not initialize tray icon: {e}")
    
    def main_loop(self):
        """Main application loop"""
        logger.info("="*60)
        logger.info("Enhanced Hidden Console App Started")
        logger.info("="*60)
        logger.info("Hotkeys:")
        logger.info("  Ctrl+Space  - Toggle window visibility")
        logger.info("  Escape      - Hide window")
        logger.info("  Ctrl+Alt+Q  - Quit application")
        
        if SYSTRAY_AVAILABLE:
            logger.info("  System Tray - Right-click for menu")
        
        logger.info("="*60)
        
        # Hide window initially
        self.hide_window()
        
        # Setup hotkeys
        self.setup_hotkeys()
        
        # Setup tray icon (optional)
        if SYSTRAY_AVAILABLE:
            self.setup_tray_icon()
        
        # Main loop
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
        """Cleanup on exit"""
        logger.info("Cleaning up...")
        self.running = False
        
        try:
            keyboard.remove_all_hotkeys()
        except:
            pass
        
        if self.tray_icon:
            try:
                self.tray_icon.shutdown()
            except:
                pass
        
        logger.info("Application ended")
    
    def run(self):
        """Run the application"""
        self.main_loop()


if __name__ == '__main__':
    try:
        app = EnhancedHiddenApp()
        app.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
