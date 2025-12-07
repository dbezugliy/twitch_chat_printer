from escpos.printer import Win32Raw
from PIL import Image
import os

def print_ticket(filename="preview.png"):
    printer = Win32Raw("RONGTA")
    printer.profile.profile_data['media']['width']['pixels'] = 576

    img = Image.open(filename)
    img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    
    flipped_filename = "preview_flipped.png"
    img.save(flipped_filename)

    printer.image(flipped_filename, impl="bitImageColumn", center=True)
    #printer.image(filename, impl="bitImageColumn", center=True)
    printer.cut()

if __name__ == "__main__":
    print_ticket()