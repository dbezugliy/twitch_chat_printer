from PIL import Image, ImageDraw, ImageFont, ImageSequence
from datetime import datetime
 
WIDTH = 576
MARGIN_X = 45
BADGE_SIZE = 28
CANVAS_H = 6000
CHARACTER_LIMIT = 400 

def hyphenate_word(word, font, max_width, draw):
    if not word or draw.textbbox((0, 0), word, font=font)[2] <= max_width:
        return [word]
    
    hyphen_w = draw.textbbox((0, 0), "-", font=font)[2]
    chunks, current = [], ""
    
    for char in word:
        if draw.textbbox((0, 0), current + char, font=font)[2] <= max_width - hyphen_w:
            current += char
        else:
            chunks.append(current + "-")
            current = char
    
    return chunks + [current] if current else chunks

def wrap_mixed_content(parts, font, max_width, draw, font_size, scale=1.0):
    lines, line, w = [], [], 0
    space = draw.textbbox((0, 0), " ", font=font)[2]
    img_h = int(font_size * 1.1 * scale)

    def get_w(p):
        if isinstance(p, dict):
            return int(img_h * (p['width'] / p['height']))
        return draw.textbbox((0, 0), p, font=font)[2]

    processed_parts = []
    for p in parts:
        if isinstance(p, str) and get_w(p) > max_width:
            processed_parts.extend(hyphenate_word(p, font, max_width, draw))
        else:
            processed_parts.append(p)

    for p in processed_parts:
        pw = get_w(p)
        
        if w + pw > max_width and line:
            lines.append(line)
            line, w = [], 0
            
        if isinstance(p, dict) and pw > max_width:
            lines.append([p])
            continue

        line.append(p)
        w += pw + space

    return lines + [line] if line else lines

def wrap_sender_with_badges(sender, badges, font, max_width, badge_size, badge_spacing=5):
    draw_temp = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    
    name_w = draw_temp.textbbox((0, 0), sender, font=font)[2]
    badge_w = len(badges) * (badge_size + badge_spacing) if badges else 0
    total_w = name_w + badge_w
    
    if total_w <= max_width:
        return [(badges, sender, name_w, badge_w)]
    
    if badge_w <= max_width and name_w <= max_width:
        return [(badges, None, 0, badge_w), ([], sender, name_w, 0)]
    
    if name_w > max_width:
        truncated = sender
        while len(truncated) > 0:
            test = truncated + "..."
            test_w = draw_temp.textbbox((0, 0), test, font=font)[2]
            if test_w <= max_width:
                return [(badges if badge_w <= max_width else [], test, test_w, badge_w if badge_w <= max_width else 0)]
            truncated = truncated[:-1]

    return [([], sender, name_w, 0)]

def create_ticket(title, sender, badges=None, animate=False):
    img = Image.new('L', (WIDTH, CANVAS_H), 'white')
    draw = ImageDraw.Draw(img)

    if isinstance(title, str):
        title = title.split()
    
    score = sum(len(p) if isinstance(p, str) else 5 for p in title)
    font_size = max(24, int(70 * (1 - (score / CHARACTER_LIMIT))))

    #SINGLE EMOTE NOT TEXT CHECK
    is_single_emote = (
        len(title) == 1 and 
        isinstance(title[0], dict) and 
        title[0].get('type') == 'image'
    )
    
    emote_scale = 1.0
    if is_single_emote and (not animate):
        emote = title[0]
        max_w = WIDTH - (MARGIN_X * 4)
        emote_scale = max_w / emote['width']

    font_main = ImageFont.truetype("fonts/NickTitling.ttf", font_size)
    font_meta = ImageFont.truetype("fonts/NickTitling.ttf", 28)

    y = 30
    
    #Main
    max_w = WIDTH - (MARGIN_X * 2)
    lines = wrap_mixed_content(title, font_main, max_w, draw, font_size, emote_scale)
    space_w = draw.textbbox((0, 0), " ", font=font_main)[2]

    for line in lines:
        line_w = 0
        for part in line:
            if isinstance(part, dict):
                target_h = int(font_size * 1.1 * emote_scale)
                line_w += int(target_h * (part['width'] / part['height']))
            else:
                line_w += draw.textbbox((0, 0), part, font=font_main)[2]
            line_w += space_w
        line_w -= space_w
        
        current_x = (WIDTH - line_w) // 2
        
        line_h = font_size
        for part in line:
            if isinstance(part, dict):
                target_h = int(font_size * 1.1 * emote_scale)
                line_h = max(line_h, target_h)
        
        if animate:
            for part in line:
                if isinstance(part, dict):
                    with Image.open(part['path']) as tmp:
                        if getattr(tmp, "is_animated", False):
                            frames = min(tmp.n_frames, 60)
                            line_h = max(line_h, int(font_size * 1.1 * emote_scale * frames))

        for part in line:
            if isinstance(part, dict):
                with Image.open(part['path']) as part_img:
                    is_anim = getattr(part_img, "is_animated", False) and animate
                    target_h = int(font_size * 1.1 * emote_scale)
                    target_w = int(target_h * (part_img.width / part_img.height))
                    
                    frames = []
                    if is_anim:
                        for f in ImageSequence.Iterator(part_img):
                            frames.append(f.copy())
                            if len(frames) >= 60:
                                break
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
                current_x += draw.textbbox((0, 0), part, font=font_main)[2]
            
            current_x += space_w
        
        y += line_h + 15

    y += 40
    draw.line([(40, y), (WIDTH-40, y)], fill='black', width=8)
    y += 15

    #Sender & Badges
    if sender:
        sender_lines = wrap_sender_with_badges(
            sender, 
            badges or [], 
            font_meta, 
            WIDTH - 80,
            BADGE_SIZE
        )
        
        for line_badges, line_name, name_w, badge_w in sender_lines:
            total_w = name_w + badge_w
            start_x = (WIDTH - total_w) // 2
            
            if line_badges:
                for b_path in line_badges:
                    with Image.open(b_path) as b_img:
                        b_img = b_img.convert("RGBA").resize((BADGE_SIZE, BADGE_SIZE))
                        bg = Image.new("RGB", b_img.size, (255, 255, 255))
                        bg.paste(b_img, mask=b_img.split()[3])
                        img.paste(bg, (start_x, y))
                        start_x += BADGE_SIZE + 5
            
            if line_name:
                draw.text((start_x, y), line_name, fill='black', font=font_meta)
            
            y += BADGE_SIZE + 10
        
        y += 20
        draw.line([(40, y), (WIDTH-40, y)], fill='black', width=8)
        y += 30

    #Footer
    dt = datetime.now()
    draw.text((40, y), dt.strftime('%Y-%m-%d'), fill='black', font=font_meta)
    
    time_str = dt.strftime('%H:%M')
    time_w = draw.textbbox((0, 0), time_str, font=font_meta)[2]
    draw.text((WIDTH - time_w - 40, y), time_str, fill='black', font=font_meta)
    y += 50

    img = img.crop((0, 0, WIDTH, y))
    img.save('preview.png')
    return 'preview.png'