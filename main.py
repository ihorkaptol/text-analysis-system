import tkinter as tk

from textsys.gui.app import App


def main():
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("khnure.textsys.gui")
    except (ImportError, AttributeError):
        pass
    root = tk.Tk()
    app = App(root)
    root.mainloop()


if __name__ == "__main__":
    main()