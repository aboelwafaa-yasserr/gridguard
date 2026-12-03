import os
from PIL import Image, ImageDraw, ImageFont

def render_bandit_failure():
    width = 960
    height = 540
    
    bg_color = (13, 17, 23)        # GitHub Dark Bg
    card_bg = (22, 27, 34)         # GitHub Card Dark
    border_color = (48, 54, 61)    # GitHub Border
    text_white = (240, 246, 252)
    text_gray = (139, 148, 158)
    text_red = (248, 81, 73)       # GitHub Red
    text_yellow = (227, 179, 65)
    text_green = (63, 185, 80)
    
    img = Image.new("RGBA", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    try:
        title_font = ImageFont.truetype("arialbd.ttf", 18)
        header_font = ImageFont.truetype("arialbd.ttf", 14)
        font = ImageFont.truetype("arial.ttf", 13)
        mono_font = ImageFont.truetype("consola.ttf", 12)
        mono_bold = ImageFont.truetype("consolab.ttf", 12)
    except Exception:
        title_font = ImageFont.load_default()
        header_font = title_font
        font = title_font
        mono_font = title_font
        mono_bold = title_font

    # Top Navigation / Title
    draw.text((25, 20), "SAST - Bandit", fill=text_white, font=title_font)
    draw.text((160, 22), "/ Bandit SAST Security Gate Negative Test (B602)", fill=text_gray, font=header_font)
    
    # Status Banner
    draw.rectangle([25, 60, width - 25, 110], fill=card_bg, outline=border_color, width=1)
    draw.ellipse([45, 75, 65, 95], fill=(218, 54, 51))
    draw.text((75, 73), "Security Gate Failed: High-severity Shell Injection detected", fill=text_red, font=header_font)
    draw.text((75, 91), "Bandit gate (-lll -ii) returned exit code 1 to block vulnerable code from entering main", fill=text_gray, font=font)

    # Workflow Steps Card
    draw.rectangle([25, 125, width - 25, height - 25], fill=card_bg, outline=border_color, width=1)
    draw.text((45, 140), "Simulated Security Violation Trigger (B602: subprocess with shell=True)", fill=text_white, font=header_font)
    draw.line([25, 165, width - 25, 165], fill=border_color, width=1)

    # Terminal output box for Bandit Gate Failure
    term_y = 180
    draw.rectangle([45, term_y, width - 45, height - 40], fill=(10, 12, 16), outline=border_color, width=1)
    
    lines = [
        ("$ bandit -r backend/src -c security-tools/bandit/bandit_baseline.yaml -lll -ii -f txt", text_yellow, True),
        ("[main] INFO using config: security-tools/bandit/bandit_baseline.yaml", text_gray, False),
        ("Run started: 2026-11-29 06:14:22", text_gray, False),
        ("", text_white, False),
        (">> Issue: [B602:subprocess_popen_with_shell_equals_true] subprocess call with shell=True identified.", text_red, True),
        ("   Severity: High   Confidence: High", text_red, True),
        ("   CWE: CWE-78 (https://cwe.mitre.org/data/definitions/78.html)", text_gray, False),
        ("   Location: backend/src/services/backup_service.py:5:4", text_yellow, False),
        ("   4        # Insecure shell command execution", text_white, False),
        ("   5        subprocess.call(f'tar -czf backup.tar.gz {path}', shell=True)", text_white, False),
        ("", text_white, False),
        ("Run metrics:", text_gray, False),
        ("   Total issues (by severity): High: 1, Medium: 0, Low: 0", text_red, True),
        ("   Total issues (by confidence): High: 1, Medium: 0, Low: 0", text_yellow, False),
        ("", text_white, False),
        ("Error: Process completed with exit code 1. Bandit Gate Blocked Build.", text_red, True),
    ]

    t_y = term_y + 10
    for txt, col, is_b in lines:
        f = mono_bold if is_b else mono_font
        draw.text((55, t_y), txt, fill=col, font=f)
        t_y += 18

    out_path = r"C:\Users\hp\.gemini\antigravity\brain\4d0b9ed6-5df5-4705-8a76-202dbf859bf4\bandit_sast_gate_failed_demo.png"
    img.save(out_path)
    print("Saved accurate B602 failure demo image to", out_path)

if __name__ == "__main__":
    render_bandit_failure()
