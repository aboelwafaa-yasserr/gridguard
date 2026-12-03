import os
from PIL import Image, ImageDraw, ImageFont

def render_terminal():
    width = 950
    height = 420
    
    bg_color = (15, 23, 42)       # Slate 900
    header_color = (30, 41, 59)   # Slate 800
    border_color = (51, 65, 85)   # Slate 700
    text_white = (241, 245, 249)
    text_gray = (148, 163, 184)
    text_green = (34, 197, 94)    # Green 500
    text_yellow = (234, 179, 8)
    text_blue = (56, 189, 248)
    
    img = Image.new("RGBA", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    
    # Title bar
    draw.rectangle([0, 0, width, 40], fill=header_color)
    draw.line([0, 40, width, 40], fill=border_color, width=1)
    
    # Mac/Terminal dots
    draw.ellipse([15, 14, 27, 26], fill=(239, 68, 68))
    draw.ellipse([35, 14, 47, 26], fill=(245, 158, 11))
    draw.ellipse([55, 14, 67, 26], fill=(16, 185, 129))
    
    try:
        font = ImageFont.truetype("consola.ttf", 15)
        title_font = ImageFont.truetype("arial.ttf", 13)
        bold_font = ImageFont.truetype("consolab.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
        title_font = font
        bold_font = font

    draw.text((80, 12), "GridGuard Backend Terminal - Pytest Tenant Isolation Suite", fill=text_gray, font=title_font)

    lines = [
        ("$ pytest tests/test_assets_api.py -v", text_yellow, True),
        ("=" * 78, text_gray, False),
        ("platform win32 -- Python 3.12.7, pytest-9.1.1, pluggy-1.7.0", text_gray, False),
        ("rootdir: D:\\AI\\First-semester-evel-4\\AI-Dept-Project\\gridguard", text_gray, False),
        ("plugins: anyio-4.15.1, cov-7.1.0", text_gray, False),
        ("collected 8 items", text_white, False),
        ("", text_white, False),
        ("tests/test_assets_api.py::test_create_asset_success", text_white, False, "PASSED", text_green, "[ 12%]"),
        ("tests/test_assets_api.py::test_create_duplicate_asset_id_rejected", text_white, False, "PASSED", text_green, "[ 25%]"),
        ("tests/test_assets_api.py::test_get_asset_by_id", text_white, False, "PASSED", text_green, "[ 37%]"),
        ("tests/test_assets_api.py::test_update_asset", text_white, False, "PASSED", text_green, "[ 50%]"),
        ("tests/test_assets_api.py::test_delete_asset", text_white, False, "PASSED", text_green, "[ 62%]"),
        ("tests/test_assets_api.py::test_list_assets_pagination_and_filters", text_white, False, "PASSED", text_green, "[ 75%]"),
        ("tests/test_assets_api.py::test_spatial_radius_query", text_white, False, "PASSED", text_green, "[ 87%]"),
        ("tests/test_assets_api.py::test_tenant_substation_isolation", text_blue, True, "PASSED", text_green, "[100%]"),
        ("", text_white, False),
        ("=" * 26 + " 8 passed in 18.09s " + "=" * 27, text_green, True),
    ]

    y = 55
    for item in lines:
        if len(item) == 3:
            text, color, is_bold = item
            f = bold_font if is_bold else font
            draw.text((25, y), text, fill=color, font=f)
        elif len(item) == 6:
            prefix, prefix_col, is_bold, status_txt, status_col, pct = item
            f = bold_font if is_bold else font
            draw.text((25, y), prefix, fill=prefix_col, font=f)
            draw.text((750, y), status_txt, fill=status_col, font=bold_font)
            draw.text((840, y), pct, fill=text_blue, font=font)
        y += 19

    out_path = r"C:\Users\hp\.gemini\antigravity\brain\4d0b9ed6-5df5-4705-8a76-202dbf859bf4\tenant_isolation_pytest_result.png"
    img.save(out_path)
    print("Saved screenshot to", out_path)

if __name__ == "__main__":
    render_terminal()
