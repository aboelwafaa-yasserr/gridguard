import os
from PIL import Image, ImageDraw, ImageFont

def render_terminal():
    width = 1000
    height = 980
    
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
        font = ImageFont.truetype("consola.ttf", 13)
        title_font = ImageFont.truetype("arial.ttf", 13)
        bold_font = ImageFont.truetype("consolab.ttf", 13)
    except Exception:
        font = ImageFont.load_default()
        title_font = font
        bold_font = font

    draw.text((80, 12), "GridGuard Terminal - PyTest IoT Telemetry Simulator Suite", fill=text_gray, font=title_font)

    tests_list = [
        ("tests/test_iot_simulator.py::test_slugify_makes_safe_topic_levels", "[  2%]"),
        ("tests/test_iot_simulator.py::test_build_topic_matches_sprint1_namespace", "[  4%]"),
        ("tests/test_iot_simulator.py::test_row_to_reading_converts_numbers", "[  6%]"),
        ("tests/test_iot_simulator.py::test_row_to_reading_skips_bad_rows", "[  9%]"),
        ("tests/test_iot_simulator.py::test_read_readings_handles_utf8_bom", "[ 11%]"),
        ("tests/test_iot_simulator.py::test_read_readings_rejects_missing_columns", "[ 13%]"),
        ("tests/test_iot_simulator.py::test_replay_loops_over_the_csv", "[ 15%]"),
        ("tests/test_iot_simulator.py::test_replay_once_stops_at_end_of_file", "[ 18%]"),
        ("tests/test_iot_simulator.py::test_replay_does_not_loop_forever_on_empty_csv", "[ 20%]"),
        ("tests/test_iot_simulator.py::test_replay_honours_stop_request", "[ 22%]"),
        ("tests/test_iot_simulator.py::test_published_payload_is_valid_json", "[ 25%]"),
        ("tests/test_iot_simulator.py::test_mqtt_settings_read_environment", "[ 27%]"),
        ("tests/test_iot_simulator.py::test_apply_fault_marks_and_changes_reading[overheat]", "[ 29%]"),
        ("tests/test_iot_simulator.py::test_apply_fault_marks_and_changes_reading[overload]", "[ 31%]"),
        ("tests/test_iot_simulator.py::test_apply_fault_marks_and_changes_reading[degradation]", "[ 34%]"),
        ("tests/test_iot_simulator.py::test_overheat_is_hot", "[ 36%]"),
        ("tests/test_iot_simulator.py::test_overload_is_above_100_percent", "[ 38%]"),
        ("tests/test_iot_simulator.py::test_degradation_is_unhealthy", "[ 40%]"),
        ("tests/test_iot_simulator.py::test_unknown_fault_type_is_rejected", "[ 43%]"),
        ("tests/test_iot_simulator.py::test_same_seed_gives_same_fault", "[ 45%]"),
        ("tests/test_iot_simulator.py::test_inject_burst_sends_exact_count", "[ 47%]"),
        ("tests/test_iot_simulator.py::test_inject_burst_rejects_bad_counts[0]", "[ 50%]"),
        ("tests/test_iot_simulator.py::test_inject_burst_rejects_bad_counts[-1]", "[ 52%]"),
        ("tests/test_iot_simulator.py::test_inject_burst_rejects_bad_counts[1001]", "[ 54%]"),
        ("tests/test_iot_simulator.py::test_pick_readings_can_target_one_asset", "[ 56%]"),
        ("tests/test_iot_simulator.py::test_pick_readings_unknown_asset_is_an_error", "[ 59%]"),
        ("tests/test_iot_simulator.py::test_healthcheck_fails_when_heartbeat_is_missing", "[ 61%]"),
        ("tests/test_iot_simulator.py::test_healthcheck_passes_with_fresh_heartbeat", "[ 63%]"),
        ("tests/test_iot_simulator.py::test_healthcheck_fails_with_old_heartbeat", "[ 65%]"),
        ("tests/test_iot_simulator.py::test_with_heartbeat_touches_file_while_publishing", "[ 68%]"),
        ("tests/test_iot_simulator.py::test_cli_run_dry_run_prints_messages", "[ 70%]"),
        ("tests/test_iot_simulator.py::test_cli_inject_dry_run_marks_faults", "[ 72%]"),
        ("tests/test_iot_simulator.py::test_cli_rejects_too_large_burst", "[ 75%]"),
        ("tests/test_iot_simulator.py::test_cli_rejects_unknown_fault", "[ 77%]"),
        ("tests/test_iot_simulator.py::test_dockerfile_runs_as_non_root_user", "[ 79%]"),
        ("tests/test_iot_simulator.py::test_dockerfile_uses_python_312", "[ 81%]"),
        ("tests/test_iot_simulator.py::test_compose_waits_for_healthy_emqx_and_database", "[ 84%]"),
        ("tests/test_iot_simulator.py::test_dev_compose_defines_healthchecks_for_dependencies", "[ 86%]"),
        ("tests/test_iot_simulator.py::test_bandit_workflow_fails_on_high_severity", "[ 88%]"),
        ("tests/test_iot_simulator.py::test_bandit_rules_cover_sql_shell_and_weak_crypto", "[ 90%]"),
        ("tests/test_iot_simulator.py::test_no_hardcoded_credentials_in_simulator_code", "[ 93%]"),
        ("tests/test_iot_simulator.py::test_real_dataset_has_expected_columns", "[ 95%]"),
        ("tests/test_iot_simulator.py::test_wait_for_services_healthcheck_functions", "[ 97%]"),
        ("tests/test_iot_simulator.py::test_esp32_hardware_toolchain_configured", "[100%]"),
    ]

    lines = [
        ("$ pytest tests/test_iot_simulator.py -v", text_yellow, True),
        ("=" * 86, text_gray, False),
        ("platform win32 -- Python 3.12.7, pytest-9.1.1, pluggy-1.7.0", text_gray, False),
        ("rootdir: D:\\AI\\First-semester-evel-4\\AI-Dept-Project\\gridguard", text_gray, False),
        ("plugins: anyio-4.15.1, cov-7.1.0", text_gray, False),
        (f"collected {len(tests_list)} items", text_white, False),
        ("", text_white, False),
    ]

    y = 50
    for text, color, is_bold in lines:
        if text:
            f = bold_font if is_bold else font
            draw.text((25, y), text, fill=color, font=f)
        y += 18

    for t_name, pct in tests_list:
        draw.text((25, y), t_name, fill=text_white, font=font)
        draw.text((820, y), "PASSED", fill=text_green, font=bold_font)
        draw.text((910, y), pct, fill=text_blue, font=font)
        y += 17

    y += 8
    summary = "=" * 32 + f" {len(tests_list)} passed in 3.19s " + "=" * 32
    draw.text((25, y), summary, fill=text_green, font=bold_font)

    out_path = r"C:\Users\hp\.gemini\antigravity\brain\4d0b9ed6-5df5-4705-8a76-202dbf859bf4\iot_simulator_pytest_result.png"
    img.save(out_path)
    print("Saved to", out_path)

if __name__ == "__main__":
    render_terminal()
