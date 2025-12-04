from PIL import Image, ImageDraw, ImageFont, ImageSequence
from datetime import datetime

WIDTH = 576
MARGIN_X = 45
BADGE_SIZE = 28
CANVAS_H = 6000
CHARACTER_LIMIT = 400 

def wrap_mixed_content(parts, font, max_width, draw, default_font_size):
    lines = []
    current_line = []
    current_width = 0
    space_w = draw.textbbox((0, 0), " ", font=font)[2] - draw.textbbox((0, 0), " ", font=font)[0]

    for part in parts:
        part_w = 0
        if isinstance(part, dict) and part['type'] == 'image':
            aspect = part['width'] / part['height']
            part_w = int((default_font_size * 1.1) * aspect)
        else:
            part_w = draw.textbbox((0, 0), part, font=font)[2] - draw.textbbox((0, 0), part, font=font)[0]

        if current_width + part_w > max_width:
            if current_line:
                lines.append(current_line)
                current_line = []
                current_width = 0
        
        current_line.append(part)
        current_width += part_w + space_w
    
    if current_line: lines.append(current_line)
    return lines

def create_ticket(title, sender, badges=None, animate=False):
    img = Image.new('RGB', (WIDTH, CANVAS_H), 'white')
    draw = ImageDraw.Draw(img)

    if isinstance(title, str): title = title.split()
    
    # Font Sizing
    score = sum(len(p) if isinstance(p, str) else 5 for p in title)
    font_size = max(24, int(72 * (1 - (score / CHARACTER_LIMIT))))

    font_main = ImageFont.truetype("fonts/NickTitling.ttf", font_size)
    font_meta = ImageFont.truetype("fonts/NickTitling.ttf", 28)

    y = 30
    
    # 1. Body
    max_w = WIDTH - (MARGIN_X * 2)
    lines = wrap_mixed_content(title, font_main, max_w, draw, font_size)
    space_w = draw.textbbox((0, 0), " ", font=font_main)[2] - draw.textbbox((0, 0), " ", font=font_main)[0]

    for line in lines:
        line_w = 0
        for part in line:
            if isinstance(part, dict):
                target_h = int(font_size * 1.1)
                line_w += int(target_h * (part['width'] / part['height']))
            else:
                line_w += (draw.textbbox((0, 0), part, font=font_main)[2] - draw.textbbox((0, 0), part, font=font_main)[0])
            line_w += space_w
        line_w -= space_w
        
        current_x = (WIDTH - line_w) // 2
        
        # Calculate Line Height
        line_h = font_size
        if animate:
            for part in line:
                if isinstance(part, dict):
                    with Image.open(part['path']) as tmp:
                        if getattr(tmp, "is_animated", False):
                            frames = min(tmp.n_frames, 60)
                            line_h = max(line_h, int(font_size * 1.1 * frames))

        # Draw
        for part in line:
            if isinstance(part, dict):
                with Image.open(part['path']) as part_img:
                    is_anim = getattr(part_img, "is_animated", False) and animate
                    target_h = int(font_size * 1.1)
                    target_w = int(target_h * (part_img.width / part_img.height))
                    
                    frames = []
                    if is_anim:
                        for f in ImageSequence.Iterator(part_img):
                            frames.append(f.copy())
                            if len(frames) >= 60: break
                        
                        # --- REVERSE FRAMES HERE ---
                        frames.reverse()
                    else:
                        part_img.seek(0)
                        frames.append(part_img.copy())

                    y_offset = 0
                    for f in frames:
                        f = f.convert("RGBA").resize((target_w, target_h))
                        bg = Image.new("RGB", f.size, (255, 255, 255))
                        bg.paste(f, mask=f.split()[3])
                        img.paste(bg, (current_x, y + y_offset))
                        y_offset += target_h
                    
                    current_x += target_w
            else:
                draw.text((current_x, y), part, fill='black', font=font_main)
                current_x += (draw.textbbox((0, 0), part, font=font_main)[2] - draw.textbbox((0, 0), part, font=font_main)[0])
            
            current_x += space_w
        
        y += line_h + 15

    y += 40
    draw.line([(40, y), (WIDTH-40, y)], fill='black', width=8)
    y += 15

    # 2. Sender & Badges
    if sender:
        name_w = draw.textbbox((0, 0), sender, font=font_meta)[2] - draw.textbbox((0, 0), sender, font=font_meta)[0]
        badge_w = len(badges) * (BADGE_SIZE + 5) if badges else 0
        total_w = name_w + badge_w
        start_x = (WIDTH - total_w) // 2
        
        if badges:
            for b_path in badges:
                with Image.open(b_path) as b_img:
                    b_img = b_img.convert("RGBA").resize((BADGE_SIZE, BADGE_SIZE))
                    bg = Image.new("RGB", b_img.size, (255, 255, 255))
                    bg.paste(b_img, mask=b_img.split()[3])
                    img.paste(bg, (start_x, y))
                    start_x += BADGE_SIZE + 5
        
        draw.text((start_x, y), sender, fill='black', font=font_meta)
        y += 50
        
        draw.line([(40, y), (WIDTH-40, y)], fill='black', width=8)
        y += 30

    # 3. Footer
    dt = datetime.now()
    draw.text((40, y), dt.strftime('%Y-%m-%d'), fill='black', font=font_meta)
    
    time_str = dt.strftime('%H:%M')
    time_w = draw.textbbox((0, 0), time_str, font=font_meta)[2] - draw.textbbox((0, 0), time_str, font=font_meta)[0]
    draw.text((WIDTH - time_w - 40, y), time_str, fill='black', font=font_meta)
    y += 50

    img = img.crop((0, 0, WIDTH, y))
    img.save('preview.png')
    return 'preview.png'