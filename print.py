from escpos.printer import Win32Raw
import os

def print_ticket(filename="preview.png"):
    printer = Win32Raw("RONGTA")
    printer.profile.profile_data['media']['width']['pixels'] = 576
    printer.image(filename, impl="bitImageColumn", center=True)
    printer.cut()

if __name__ == "__main__":
    print_ticket()