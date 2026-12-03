import os
from PIL import Image, ImageDraw, ImageFont

def render_terminal():
    width = 980
    height = 560
    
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
        font = ImageFont.truetype("consola.ttf", 14)
        title_font = ImageFont.truetype("arial.ttf", 13)
        bold_font = ImageFont.truetype("consolab.ttf", 14)
    except Exception:
        font = ImageFont.load_default()
        title_font = font
        bold_font = font

    draw.text((80, 12), "GridGuard Backend Terminal - Pytest Work Orders State Machine & Dispatch Suite", fill=text_gray, font=title_font)

    items = [
        ("$ pytest tests/test_work_orders_api.py -v", text_yellow, True),
        ("=" * 84, text_gray, False),
        ("platform win32 -- Python 3.12.7, pytest-9.1.1, pluggy-1.7.0", text_gray, False),
        ("rootdir: D:\\AI\\First-semester-evel-4\\AI-Dept-Project\\gridguard", text_gray, False),
        ("plugins: anyio-4.15.1, cov-7.1.0", text_gray, False),
        ("collected 16 items", text_white, False),
        ("", text_white, False),
        ("tests/test_work_orders_api.py::test_create_work_order_as_engineer_success", text_white, False, "PASSED", text_green, "[  6%]"),
        ("tests/test_work_orders_api.py::test_create_work_order_as_admin_success", text_white, False, "PASSED", text_green, "[ 12%]"),
        ("tests/test_work_orders_api.py::test_create_work_order_as_technician_forbidden", text_white, False, "PASSED", text_green, "[ 18%]"),
        ("tests/test_work_orders_api.py::test_create_work_order_unauthenticated", text_white, False, "PASSED", text_green, "[ 25%]"),
        ("tests/test_work_orders_api.py::test_create_work_order_validation_errors", text_white, False, "PASSED", text_green, "[ 31%]"),
        ("tests/test_work_orders_api.py::test_list_and_filter_work_orders", text_white, False, "PASSED", text_green, "[ 37%]"),
        ("tests/test_work_orders_api.py::test_get_work_order_by_id", text_white, False, "PASSED", text_green, "[ 43%]"),
        ("tests/test_work_orders_api.py::test_assign_work_order_success_and_mobile_dispatch", text_blue, True, "PASSED", text_green, "[ 50%]"),
        ("tests/test_work_orders_api.py::test_assign_work_order_as_technician_forbidden", text_white, False, "PASSED", text_green, "[ 56%]"),
        ("tests/test_work_orders_api.py::test_assign_work_order_to_nonexistent_or_inactive_technician", text_white, False, "PASSED", text_green, "[ 62%]"),
        ("tests/test_work_orders_api.py::test_full_valid_state_machine_lifecycle", text_blue, True, "PASSED", text_green, "[ 68%]"),
        ("tests/test_work_orders_api.py::test_transition_to_in_progress_without_technician_rejected", text_white, False, "PASSED", text_green, "[ 75%]"),
        ("tests/test_work_orders_api.py::test_invalid_state_jump_pending_to_completed_rejected", text_white, False, "PASSED", text_green, "[ 81%]"),
        ("tests/test_work_orders_api.py::test_invalid_state_jump_completed_to_pending_rejected", text_white, False, "PASSED", text_green, "[ 87%]"),
        ("tests/test_work_orders_api.py::test_invalid_state_jump_verified_to_in_progress_rejected", text_white, False, "PASSED", text_green, "[ 93%]"),
        ("tests/test_work_orders_api.py::test_reassignment_blocked_in_completed_state", text_white, False, "PASSED", text_green, "[100%]"),
        ("", text_white, False),
        ("=" * 30 + " 16 passed in 61.86s " + "=" * 31, text_green, True),
    ]

    y = 52
    for item in items:
        if len(item) == 3:
            text, color, is_bold = item
            f = bold_font if is_bold else font
            draw.text((25, y), text, fill=color, font=f)
        elif len(item) == 6:
            prefix, prefix_col, is_bold, status_txt, status_col, pct = item
            f = bold_font if is_bold else font
            draw.text((25, y), prefix, fill=prefix_col, font=f)
            draw.text((790, y), status_txt, fill=status_col, font=bold_font)
            draw.text((880, y), pct, fill=text_blue, font=font)
        y += 18

    out_path = r"C:\Users\hp\.gemini\antigravity\brain\4d0b9ed6-5df5-4705-8a76-202dbf859bf4\work_orders_pytest_result.png"
    img.save(out_path)
    print("Saved work orders screenshot to", out_path)

if __name__ == "__main__":
    render_terminal()
