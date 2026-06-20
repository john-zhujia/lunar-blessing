#!/usr/bin/env python3
"""
农历节日祝福提醒系统
=======================
每天检查今天（或未来N天）是否为农历传统节日，
如果是则调用 DeepSeek API 生成祝福语并推送通知。

部署方式：
  - Android + Termux（推荐，支持定时自动运行）
  - 任意平台手动运行

授权：MIT
"""

import json
import os
import sys
import datetime
import subprocess
import traceback
from datetime import date, timedelta
from typing import Optional, List, Dict, Tuple

# ---------------------------------------------------------------------------
# 依赖检查
# ---------------------------------------------------------------------------
try:
    from zhdate import ZhDate
except ImportError:
    print("[错误] 缺少 zhdate 库，请运行: pip install zhdate")
    sys.exit(1)

try:
    import requests
except ImportError:
    print("[错误] 缺少 requests 库，请运行: pip install requests")
    sys.exit(1)


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
BLESSING_MAX_CHARS = 36

# 冬至日期查找表（公历），精确到 ±1 天
WINTER_SOLSTICE: Dict[int, date] = {
    2020: date(2020, 12, 21), 2021: date(2021, 12, 21),
    2022: date(2022, 12, 22), 2023: date(2023, 12, 22),
    2024: date(2024, 12, 21), 2025: date(2025, 12, 21),
    2026: date(2026, 12, 22), 2027: date(2027, 12, 22),
    2028: date(2028, 12, 21), 2029: date(2029, 12, 21),
    2030: date(2030, 12, 22), 2031: date(2031, 12, 22),
    2032: date(2032, 12, 21), 2033: date(2033, 12, 21),
    2034: date(2034, 12, 22), 2035: date(2035, 12, 22),
}

# 清明日期查找表（公历），精确到 ±1 天
QINGMING: Dict[int, date] = {
    2020: date(2020, 4, 4), 2021: date(2021, 4, 4),
    2022: date(2022, 4, 5), 2023: date(2023, 4, 5),
    2024: date(2024, 4, 4), 2025: date(2025, 4, 4),
    2026: date(2026, 4, 5), 2027: date(2027, 4, 5),
    2028: date(2028, 4, 4), 2029: date(2029, 4, 4),
    2030: date(2030, 4, 5), 2031: date(2031, 4, 5),
    2032: date(2032, 4, 4), 2033: date(2033, 4, 4),
    2034: date(2034, 4, 5), 2035: date(2035, 4, 5),
}

# 默认农历节日列表（可被 config.json 覆盖）
DEFAULT_LUNAR_FESTIVALS = [
    {"name": "春节", "month": 1, "day": 1},
    {"name": "元宵节", "month": 1, "day": 15},
    {"name": "端午节", "month": 5, "day": 5},
    {"name": "七夕", "month": 7, "day": 7},
    {"name": "中秋节", "month": 8, "day": 15},
    {"name": "重阳节", "month": 9, "day": 9},
    {"name": "腊八节", "month": 12, "day": 8},
    {"name": "小年", "month": 12, "day": 23},
]

# 默认公历节日列表
DEFAULT_SOLAR_FESTIVALS = [
    "元旦",
    "冬至",
    "清明",
    "母亲节",
    "父亲节",
    "感恩节",
]

# API 调用失败时的备用祝福语模板
BACKUP_BLESSINGS = [
    "爸妈，{festival}到了，祝你们身体健康，天天开心！",
    "{festival}快乐！想念你们，愿爸妈一切安好。",
    "今天是{festival}，记得吃好喝好，爸妈节日快乐！",
    "{festival}到了，儿子/女儿在远方祝爸妈平安喜乐。",
    "每逢佳节倍思亲，{festival}之际，祝爸妈幸福安康。",
]


# ---------------------------------------------------------------------------
# 配置管理
# ---------------------------------------------------------------------------
def create_default_config() -> dict:
    """返回默认配置。"""
    return {
        "deepseek_api_key": "sk-请在此填写你的APIKey",
        "blessing_recipient": "爸妈",
        "advance_days": 0,
        "notification_method": "console",
        "lunar_festivals": DEFAULT_LUNAR_FESTIVALS,
        "solar_festivals": DEFAULT_SOLAR_FESTIVALS,
        "blessing_max_chars": BLESSING_MAX_CHARS,
        "extra_prompt": "",
    }


def load_config() -> dict:
    """加载配置文件，不存在则创建默认配置。"""
    if not os.path.exists(CONFIG_PATH):
        config = create_default_config()
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        print(f"[初始化] 配置文件已创建: {CONFIG_PATH}")
        print("[初始化] 请编辑该文件，填入你的 DeepSeek API Key")
        return config

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    # 合并默认值（向前兼容）
    defaults = create_default_config()
    for key in defaults:
        if key not in config:
            config[key] = defaults[key]

    return config


def apply_env_overrides(config: dict) -> dict:
    """用环境变量覆盖配置（GitHub Actions Secrets 注入）。

    环境变量:
        DEEPSEEK_API_KEY    → deepseek_api_key
        PUSHPLUS_TOKEN      → notification_uri + 自动 notification_method="wechat"
        BLESSING_RECIPIENT  → blessing_recipient
        ADVANCE_DAYS        → advance_days
        NOTIFICATION_METHOD → notification_method
        NOTIFICATION_URI    → notification_uri
    """
    if os.getenv("DEEPSEEK_API_KEY"):
        config["deepseek_api_key"] = os.getenv("DEEPSEEK_API_KEY")

    if os.getenv("PUSHPLUS_TOKEN"):
        config["notification_method"] = "wechat"
        config["notification_uri"] = os.getenv("PUSHPLUS_TOKEN")

    if os.getenv("BLESSING_RECIPIENT"):
        config["blessing_recipient"] = os.getenv("BLESSING_RECIPIENT")

    if os.getenv("ADVANCE_DAYS"):
        try:
            config["advance_days"] = int(os.getenv("ADVANCE_DAYS"))
        except ValueError:
            pass

    if os.getenv("NOTIFICATION_METHOD"):
        config["notification_method"] = os.getenv("NOTIFICATION_METHOD")

    if os.getenv("NOTIFICATION_URI"):
        config["notification_uri"] = os.getenv("NOTIFICATION_URI")

    return config


# ---------------------------------------------------------------------------
# 日期与节日计算
# ---------------------------------------------------------------------------
def get_nth_weekday_of_month(year: int, month: int, weekday: int, n: int) -> date:
    """获取某年某月第 n 个星期几的公历日期。

    Args:
        year: 年份
        month: 月份
        weekday: 星期几（0=周一, 6=周日）
        n: 第 n 个（1=第一个, 2=第二个, ...）
    """
    first = date(year, month, 1)
    days_ahead = weekday - first.weekday()
    if days_ahead < 0:
        days_ahead += 7
    first_occurrence = first + timedelta(days=days_ahead)
    return first_occurrence + timedelta(weeks=n - 1)


def get_winter_solstice(year: int) -> date:
    """获取冬至日期（公历），超出查找表则使用近似。"""
    if year in WINTER_SOLSTICE:
        return WINTER_SOLSTICE[year]
    # 回退：大多数年份是 12 月 22 日
    return date(year, 12, 22)


def get_qingming(year: int) -> date:
    """获取清明日期（公历），超出查找表则使用近似。"""
    if year in QINGMING:
        return QINGMING[year]
    return date(year, 4, 5)


def get_chuxi_date(lunar_year: int) -> date:
    """获取指定农历年的除夕公历日期（腊月最后一天）。"""
    next_first = ZhDate(lunar_year + 1, 1, 1)
    return next_first.to_datetime().date() - timedelta(days=1)


def get_today_lunar() -> "ZhDate":
    """获取今天的农历日期。"""
    return ZhDate.today()


# ---------------------------------------------------------------------------
# 节日匹配
# ---------------------------------------------------------------------------
def check_lunar_festival(
    lunar_month: int,
    lunar_day: int,
    lunar_year: int,
    solar_date: date,
    festivals: List[dict],
) -> Optional[str]:
    """检查是否匹配农历节日，返回节日名称或 None。"""
    for fest in festivals:
        if fest["month"] == lunar_month and fest["day"] == lunar_day:
            return fest["name"]

    # 特殊处理：除夕
    if lunar_month == 12:
        chuxi_date = get_chuxi_date(lunar_year)
        if solar_date == chuxi_date:
            return "除夕"

    return None


def check_solar_festival(
    solar_date: date, enabled: List[str]
) -> Optional[str]:
    """检查是否匹配公历节日，返回节日名称或 None。"""
    year = solar_date.year

    if "元旦" in enabled:
        if solar_date.month == 1 and solar_date.day == 1:
            return "元旦"

    if "冬至" in enabled:
        if solar_date == get_winter_solstice(year):
            return "冬至"

    if "清明" in enabled:
        if solar_date == get_qingming(year):
            return "清明"

    if "母亲节" in enabled:
        if solar_date == get_nth_weekday_of_month(year, 5, 6, 2):  # 5月第二个周日
            return "母亲节"

    if "父亲节" in enabled:
        if solar_date == get_nth_weekday_of_month(year, 6, 6, 3):  # 6月第三个周日
            return "父亲节"

    if "感恩节" in enabled:
        if solar_date == get_nth_weekday_of_month(year, 11, 3, 4):  # 11月第四个周四
            return "感恩节"

    return None


def check_festival(
    solar_date: date, config: dict
) -> Tuple[Optional[str], Optional[str]]:
    """检查指定日期是否匹配节日。

    Returns:
        (festival_name, festival_type) 或 (None, None)
        festival_type: "lunar" | "solar"
    """
    lunar = ZhDate.from_datetime(
        datetime.datetime(solar_date.year, solar_date.month, solar_date.day)
    )

    name = check_lunar_festival(
        lunar.lunar_month, lunar.lunar_day, lunar.lunar_year,
        solar_date, config["lunar_festivals"]
    )
    if name:
        return name, "lunar"

    name = check_solar_festival(solar_date, config["solar_festivals"])
    if name:
        return name, "solar"

    return None, None


# ---------------------------------------------------------------------------
# DeepSeek API 调用
# ---------------------------------------------------------------------------
def generate_blessing(festival_name: str, config: dict) -> Optional[str]:
    """调用 DeepSeek API 生成祝福语，失败时返回备用祝福语。

    Args:
        festival_name: 节日名称
        config: 完整配置

    Returns:
        祝福语字符串，或 None
    """
    api_key = config.get("deepseek_api_key", "").strip()
    if not api_key or api_key.startswith("sk-请"):
        return _fallback_blessing(festival_name)

    recipient = config.get("blessing_recipient", "爸妈")
    max_chars = config.get("blessing_max_chars", BLESSING_MAX_CHARS)
    extra = config.get("extra_prompt", "")

    system_prompt = (
        "你是一个贴心的节日祝福助手。每当传统节日到来，用户需要你帮忙生成"
        "一句发给父母的祝福语。\n\n"
        "要求：\n"
        f"1. 严格控制在{max_chars}字以内（标点、emoji不计入字数但尽量精简）\n"
        "2. 语气自然、温暖，像真人子女对父母说话\n"
        "3. 禁止出现「值此...之际」「在这美好的时刻」等套话\n"
        "4. 可以加1-2个适度emoji\n"
        "5. 直接输出祝福语，不要说「这是为您生成的」之类的废话\n"
        "6. 一次只生成一条，不要给多个选项"
    )
    if extra:
        system_prompt += f"\n\n额外要求：{extra}"

    user_prompt = f"今天是{festival_name}，请生成一句给{recipient}的祝福语。"

    try:
        resp = requests.post(
            DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": DEEPSEEK_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": 120,
                "temperature": 0.85,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        # 清理引用标记
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        return text
    except requests.exceptions.Timeout:
        print("[API] 请求超时，使用备用祝福语")
    except requests.exceptions.ConnectionError:
        print("[API] 网络连接失败，使用备用祝福语")
    except Exception as e:
        print(f"[API] 调用失败: {e}")

    return _fallback_blessing(festival_name)


def _fallback_blessing(festival_name: str) -> str:
    """返回预设的备用祝福语。"""
    import random

    template = random.choice(BACKUP_BLESSINGS)
    return template.format(festival=festival_name)


# ---------------------------------------------------------------------------
# 通知模块
# ---------------------------------------------------------------------------
def send_notification(
    title: str, body: str, method: str = "console", uri: str = ""
) -> bool:
    """发送通知。

    Args:
        title: 通知标题
        body: 通知正文
        method: 通知方式: "console" | "termux" | "bark" | "ntfy"
        uri: 推送服务 URI（bark/ntfy 时使用）

    Returns:
        是否成功发送
    """
    if method == "termux":
        try:
            subprocess.run(
                ["termux-notification", "-t", title, "-c", body],
                capture_output=True,
                timeout=10,
            )
            return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            print("[通知] termux-notification 不可用，回退到控制台")
            print(f"\n📢 {title}\n{'─' * 40}\n{body}\n{'─' * 40}\n")
            return False

    elif method == "wechat" and uri:
        try:
            resp = requests.post(
                "http://www.pushplus.plus/send",
                json={"token": uri.strip(), "title": title, "content": body},
                timeout=15,
            )
            data = resp.json()
            if data.get("code") == 200:
                print("[微信] 推送成功")
                return True
            else:
                print("[微信] 推送失败: " + str(data.get("msg", "未知")))
                return False
        except Exception as e:
            print("[微信] 推送异常: " + str(e))
            return False

    elif method == "bark" and uri:
        try:
            requests.get(
                f"{uri}/{title}/{body}",
                timeout=10,
            )
            return True
        except Exception as e:
            print(f"[通知] Bark 推送失败: {e}")
            return False

    elif method == "ntfy" and uri:
        try:
            requests.post(
                uri,
                data=body.encode("utf-8"),
                headers={"Title": title},
                timeout=10,
            )
            return True
        except Exception as e:
            print(f"[通知] ntfy 推送失败: {e}")
            return False

    else:
        # console 模式
        print(f"\n📢 {title}")
        print("─" * 40)
        print(body)
        print("─" * 40 + "\n")
        return True


# ---------------------------------------------------------------------------
# 节日列表展示
# ---------------------------------------------------------------------------
def list_festivals(config: dict, year: int = None):
    """列出指定年份的所有节日及其公历日期。"""
    if year is None:
        year = date.today().year

    print(f"\n{'=' * 50}")
    print(f"  {year} 年 节日祝福提醒日历")
    print(f"{'=' * 50}\n")

    events: List[Tuple[date, str, str]] = []

    # 农历节日
    for fest in config["lunar_festivals"]:
        d = ZhDate(year, fest["month"], fest["day"]).to_datetime().date()
        events.append((d, fest["name"], "农历"))

    # 除夕
    chuxi = get_chuxi_date(year)
    events.append((chuxi, "除夕", "农历"))

    # 公历节日
    if "元旦" in config["solar_festivals"]:
        events.append((date(year, 1, 1), "元旦", "公历"))
    if "冬至" in config["solar_festivals"]:
        events.append((get_winter_solstice(year), "冬至", "公历"))
    if "清明" in config["solar_festivals"]:
        events.append((get_qingming(year), "清明", "公历"))
    if "母亲节" in config["solar_festivals"]:
        events.append(
            (get_nth_weekday_of_month(year, 5, 6, 2), "母亲节", "公历")
        )
    if "父亲节" in config["solar_festivals"]:
        events.append(
            (get_nth_weekday_of_month(year, 6, 6, 3), "父亲节", "公历")
        )
    if "感恩节" in config["solar_festivals"]:
        events.append(
            (get_nth_weekday_of_month(year, 11, 3, 4), "感恩节", "公历")
        )

    events.sort()

    today = date.today()
    for d, name, kind in events:
        if d.year == year:
            marker = " ← 已过" if d < today else (" ★ 今天" if d == today else "")
            print(f"  {d}  [{kind}] {name}{marker}")


# ---------------------------------------------------------------------------
# 命令行接口
# ---------------------------------------------------------------------------
def print_usage():
    """打印使用说明。"""
    print(
        """
农历节日祝福提醒系统

用法:
  python lunar_reminder.py              # 检查今天是否是节日，生成祝福并通知
  python lunar_reminder.py --list       # 列出今年所有节日
  python lunar_reminder.py --list 2027  # 列出指定年份所有节日
  python lunar_reminder.py --check      # 仅检查今天是什么节日（不生成祝福）
  python lunar_reminder.py --test       # 测试通知和 API（不检查节日）
  python lunar_reminder.py --bless 端午 # 手动为指定节日生成祝福语
  python lunar_reminder.py --upcoming 7 # 查看未来7天内的节日
  python lunar_reminder.py --setup      # 交互式初始化配置
        """
    )


def interactive_setup():
    """交互式初始化配置。"""
    print("\n🐉 农历节日祝福提醒 - 初始配置\n")

    config = load_config()

    api_key = input(
        f"DeepSeek API Key [{config['deepseek_api_key'][:10]}...]: "
    ).strip()
    if api_key:
        config["deepseek_api_key"] = api_key

    recipient = input(
        f"祝福对象 [{config['blessing_recipient']}]: "
    ).strip()
    if recipient:
        config["blessing_recipient"] = recipient

    advance = input(
        f"提前几天提醒 (0=当天) [{config['advance_days']}]: "
    ).strip()
    if advance.isdigit():
        config["advance_days"] = int(advance)

    print("\n通知方式:")
    print("  1. console  - 控制台打印（默认）")
    print("  2. wechat   - 微信推送（PushPlus，推荐！）")
    print("  3. termux   - Termux 系统通知（Android）")
    print("  4. bark     - Bark 推送（iOS）")
    print("  5. ntfy     - ntfy.sh 推送")
    choice = input(f"选择 [{config['notification_method']}]: ").strip()
    method_map = {"1": "console", "2": "wechat", "3": "termux", "4": "bark", "5": "ntfy"}
    if choice in method_map:
        config["notification_method"] = method_map[choice]
        if method_map[choice] == "wechat":
            uri = input("  PushPlus Token (pushplus.plus 获取): ").strip()
            config["notification_uri"] = uri

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 配置已保存到 {CONFIG_PATH}")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main():
    # 解析命令行参数
    args = sys.argv[1:]

    if "--help" in args or "-h" in args:
        print_usage()
        return

    if "--setup" in args:
        interactive_setup()
        return

    config = load_config()
    config = apply_env_overrides(config)  # GitHub Actions Secrets 注入

    if "--list" in args:
        try:
            idx = args.index("--list")
            year = int(args[idx + 1]) if idx + 1 < len(args) else None
        except (ValueError, IndexError):
            year = None
        list_festivals(config, year)
        return

    if "--bless" in args:
        try:
            idx = args.index("--bless")
            festival = args[idx + 1]
        except (IndexError, ValueError):
            print("[错误] 请指定节日名称，例如: --bless 端午")
            return
        blessing = generate_blessing(festival, config)
        if blessing:
            print(f"\n✨ {festival} 祝福语:\n{blessing}\n")
        return

    if "--test" in args:
        print("[测试] 通知方式:", config["notification_method"])
        send_notification(
            "🧪 测试通知",
            "这是一条测试消息，如果你看到它说明通知配置正确。",
            config["notification_method"],
            config.get("notification_uri", ""),
        )
        print("[测试] 尝试调用 DeepSeek API...")
        blessing = generate_blessing("测试节日", config)
        if blessing:
            print(f"[测试] API 返回: {blessing}")
        return

    if "--upcoming" in args:
        try:
            idx = args.index("--upcoming")
            days = int(args[idx + 1]) if idx + 1 < len(args) else 30
        except (ValueError, IndexError):
            days = 30
        print(f"\n未来 {days} 天内的节日:\n")
        today = date.today()
        found = False
        for i in range(1, days + 1):
            d = today + timedelta(days=i)
            name, kind = check_festival(d, config)
            if name:
                remaining = (d - today).days
                print(f"  {d}  [{kind}] {name}  (还有 {remaining} 天)")
                found = True
        if not found:
            print("  无节日")
        return

    # ---- 默认模式：检查今天/未来是否是节日 ----
    advance = config.get("advance_days", 0)
    target_date = date.today() + timedelta(days=advance)
    check_only = "--check" in args

    name, kind = check_festival(target_date, config)

    if name is None:
        if not check_only:
            # 静默模式（cron 定时任务）
            pass
        else:
            lunar = ZhDate.from_datetime(
                datetime.datetime(
                    target_date.year, target_date.month, target_date.day
                )
            )
            print(
                f"{target_date} (农历{lunar.lunar_month}月{lunar.lunar_day}日)"
                f" - 非节日"
            )
        return

    # 命中节日
    prefix = "即将到来" if advance > 0 else "今天"
    print(f"[节日] {prefix}是: {name} ({kind})")

    if check_only:
        return

    # 生成祝福语
    print("[API] 正在生成祝福语...")
    blessing = generate_blessing(name, config)

    if blessing:
        # 发送通知
        send_notification(
            f"🎉 {name}祝福",
            blessing,
            config.get("notification_method", "console"),
            config.get("notification_uri", ""),
        )
    else:
        print("[错误] 无法生成祝福语")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n中断")
    except Exception as e:
        print(f"\n[严重错误] {e}")
        traceback.print_exc()
        sys.exit(1)
