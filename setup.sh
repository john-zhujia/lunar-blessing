#!/data/data/com.termux/files/usr/bin/bash
# ============================================================
# 农历节日祝福提醒系统 - Termux 一键安装脚本
# ============================================================
# 用法:
#   chmod +x setup.sh
#   ./setup.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "========================================="
echo "  农历节日祝福提醒 - Termux 安装"
echo "========================================="
echo ""

# 1. 安装 Python
echo "[1/5] 检查 Python..."
if command -v python3 >/dev/null 2>&1; then
    echo "  Python 已安装: $(python3 --version)"
else
    echo "  正在安装 Python..."
    pkg install -y python
fi

# 2. 安装 Termux:API (用于系统通知)
echo "[2/5] 检查 Termux:API..."
if command -v termux-notification >/dev/null 2>&1; then
    echo "  Termux:API 已安装"
else
    echo "  正在安装 Termux:API..."
    pkg install -y termux-api
    echo "  !!! 请确保在 Android 上也安装了 Termux:API 应用"
    echo "  !!! 下载: https://f-droid.org/packages/com.termux.api/"
fi

# 3. 安装 Python 依赖
echo "[3/5] 安装 Python 依赖..."
pip install -r "$SCRIPT_DIR/requirements.txt"

# 4. 初始化配置文件
echo "[4/5] 初始化配置..."
if [ ! -f "$SCRIPT_DIR/config.json" ]; then
    cp "$SCRIPT_DIR/config.example.json" "$SCRIPT_DIR/config.json"
    echo "  配置文件已创建: config.json"
    echo "  >>> 请编辑 config.json，填入你的 DeepSeek API Key <<<"
else
    echo "  config.json 已存在，跳过"
fi

# 5. 设置定时任务 (每天早上 8:00)
echo "[5/5] 设置定时任务..."
CRON_LINE="0 8 * * * cd $SCRIPT_DIR && python3 lunar_reminder.py"
CRON_TEMP=$(mktemp)

# 确保 crond 在运行
if ! pgrep -x crond >/dev/null 2>&1; then
    echo "  启动 cron 服务..."
    crond
fi

# 添加 crontab
crontab -l 2>/dev/null > "$CRON_TEMP" || true
if grep -q "lunar_reminder" "$CRON_TEMP" 2>/dev/null; then
    echo "  定时任务已存在，跳过"
else
    echo "$CRON_LINE" >> "$CRON_TEMP"
    crontab "$CRON_TEMP"
    echo "  已添加定时任务: 每天早上 8:00 自动检查"
fi
rm -f "$CRON_TEMP"

# 6. 后台保活设置
echo "[6/6] 后台保活设置..."
echo "  >>> 重要：防止 Android 杀死 Termux 后台 <<<"
echo ""
echo "  请手动完成以下操作："
echo "  1. 安装 Termux:Boot（开机自启）"
echo "     - 下载: https://f-droid.org/packages/com.termux.boot/"
echo "     - 安装后运行: mkdir -p ~/.termux/boot/"
echo "     - 创建启动脚本: echo 'crond' > ~/.termux/boot/start-crond"
echo "     - chmod +x ~/.termux/boot/start-crond"
echo ""
echo "  2. 关闭 Termux 的电池优化"
echo "     - Android 设置 → 应用 → Termux → 电池 → 无限制"
echo "     - 同样设置 Termux:API 和 Termux:Boot"
echo ""
echo "  3. 保持通知常驻（可选）"
echo "     - termux-notification -t \"祝福提醒\" -c \"后台运行中\" --ongoing"
echo "     - 常驻通知可大幅降低被杀概率"
echo ""

echo ""
echo "========================================="
echo "  安装完成！"
echo "========================================="
echo ""
echo "下一步:"
echo "  1. 编辑 config.json，填入 DeepSeek API Key"
echo "     nano $SCRIPT_DIR/config.json"
echo ""
echo "  2. 手动测试一次:"
echo "     cd $SCRIPT_DIR && python3 lunar_reminder.py --check"
echo ""
echo "  3. 测试通知:"
echo "     cd $SCRIPT_DIR && python3 lunar_reminder.py --test"
echo ""
echo "  4. 查看今年所有节日:"
echo "     cd $SCRIPT_DIR && python3 lunar_reminder.py --list"
echo ""
echo "  ⚠️ 务必完成上方「后台保活设置」的 3 个步骤，"
echo "     否则清空后台或重启手机后定时任务会停止！"
echo ""
echo "API Key 获取: https://platform.deepseek.com"
echo ""
