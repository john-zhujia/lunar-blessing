# 农历节日祝福提醒系统 (lunar-festival-ai-reminder)

> 让你再也不会因为忘记节日祝福而被爸妈骂 🙏  
> Automated Chinese lunar & solar festival blessing generator and reminder powered by DeepSeek AI, supporting GitHub Actions, WeChat (PushPlus), Termux, Bark, and ntfy.

每天自动检查今天是否是农历传统节日（春节、元宵、端午、七夕、中秋、重阳等），
如果是，自动调用 **DeepSeek API** 生成一句温馨的祝福语（36字以内），并推送手机通知。

---

## 功能

- 📅 **农历节日自动识别** — 春节、元宵、端午、七夕、中秋、重阳、腊八、小年、除夕
- 🌞 **公历节日支持** — 元旦、冬至、清明、母亲节、父亲节、感恩节
- 🤖 **DeepSeek AI 生成祝福** — 调用 DeepSeek API，生成自然温馨的 36 字以内祝福语
- 📲 **多渠道通知推送** — 支持微信（PushPlus）/ Termux 系统通知 / Bark (iOS) / ntfy / 控制台
- ⏰ **提前提醒** — 可配置提前 N 天提醒，节日当天从容发祝福
- 📋 **节日日历** — `--list` 查看今年所有节日日期
- 🔧 **灵活配置** — JSON 配置文件，自定义节日列表、称谓、提醒方式

---

## 快速开始

### 1. 获取 API Key

访问 [platform.deepseek.com](https://platform.deepseek.com) 注册并获取 API Key。

> 💰 费用极低：每生成一条祝福语约消耗 0.001 元，一块钱能用好几年。

### 2. 安装（Android + Termux 推荐）

```bash
# 克隆仓库并在 Termux 中安装：
git clone https://github.com/john-zhujia/lunar-festival-ai-reminder.git
cd lunar-festival-ai-reminder
chmod +x setup.sh
./setup.sh
```

安装脚本会自动：
- 安装 Python 和依赖
- 安装 Termux:API（用于系统通知）
- 创建默认配置文件
- 设置每天早上 8:00 的定时任务

### 3. 配置

编辑 `config.json`，填入你的 API Key：

```bash
nano config.json
```

```json
{
  "deepseek_api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "blessing_recipient": "爸妈",
  "advance_days": 0,
  "notification_method": "termux",
  ...
}
```

### 4. 测试

```bash
# 检查今天是什么节日
python lunar_reminder.py --check

# 列出今年所有节日
python lunar_reminder.py --list

# 测试通知和 API
python lunar_reminder.py --test
```

---

## 使用说明

### 命令行参数

| 命令 | 说明 |
|------|------|
| `python lunar_reminder.py` | 默认模式：检查今天是否是节日，生成祝福并通知 |
| `--check` | 仅检查今天是什么节（不生成祝福） |
| `--list` | 列出今年所有节日 |
| `--list 2027` | 列出 2027 年所有节日 |
| `--upcoming 30` | 查看未来 30 天内的节日 |
| `--bless 端午` | 手动为指定节日生成祝福语 |
| `--test` | 测试通知和 API 是否正常 |
| `--setup` | 交互式初始化配置 |
| `--help` | 显示帮助 |

### 配置文件 (config.json)

| 字段 | 说明 | 默认值 |
|------|------|--------|
| `deepseek_api_key` | DeepSeek API Key | 空（必填） |
| `blessing_recipient` | 祝福对象称谓 | `"爸妈"` |
| `advance_days` | 提前几天提醒 | `0`（当天） |
| `notification_method` | 通知方式：`console`/`wechat`/`termux`/`bark`/`ntfy` | `"console"` |
| `notification_uri` | wechat: PushPlus token / bark: 地址 / ntfy: topic | `""` |
| `lunar_festivals` | 自定义农历节日列表 | 见默认值 |
| `solar_festivals` | 自定义公历节日列表 | `["元旦","冬至","清明","母亲节","父亲节","感恩节"]` |
| `blessing_max_chars` | 祝福语最大字数 | `36` |
| `extra_prompt` | 额外的 prompt 要求 | `""` |

### 通知方式详解

**wechat**（⭐ 推荐）：通过 PushPlus 推送到**微信**，效果等同小程序提醒。
- 打开 [pushplus.plus](https://www.pushplus.plus) → 微信扫码登录 → 复制你的 Token
- 在 `notification_uri` 填入 Token
- 免费，每天 200 条额度，祝福语绰绰有余
- 无论手机有没有 Termux，微信在就能收到

**console**（默认）：打印到控制台，适合手动运行。

**termux**（Android）：使用系统通知栏推送。
- 需要安装 Termux:API 应用（[F-Droid 下载](https://f-droid.org/packages/com.termux.api/)）
- 在 Android 设置中给 Termux 通知权限

**bark**（iOS）：通过 Bark 推送到 iPhone。
- 在 App Store 下载 Bark 应用
- 在 `notification_uri` 填入你的 Bark 地址，如 `https://api.day.app/yourkey`

**ntfy**：通过 ntfy.sh 推送到任意设备。
- 在 `notification_uri` 填入你的 ntfy topic，如 `https://ntfy.sh/your-topic`

---

### 零后台方案：GitHub Actions + 微信推送 ⭐

**完全不需要手机后台。** 代码放 GitHub，每天自动运行，微信直接收祝福。

#### 1. 上传到 GitHub

在 [github.com](https://github.com) 创建新仓库（可以设为私有），把整个 `lunar_blessing` 文件夹推上去：

```bash
cd lunar_blessing
git init
git add .
git commit -m "农历节日祝福提醒"
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

#### 2. 设置 Secrets

在仓库页面：**Settings → Secrets and variables → Actions → New repository secret**

| Secret 名称 | 内容 |
|------------|------|
| `DEEPSEEK_API_KEY` | 你的 DeepSeek API Key（sk-...） |
| `PUSHPLUS_TOKEN` | 你的 PushPlus Token（pushplus.plus 获取） |

可选 Secrets：
| Secret 名称 | 内容 | 默认值 |
|------------|------|--------|
| `BLESSING_RECIPIENT` | 祝福对象 | `爸妈` |

#### 3. 手动测试

在仓库 **Actions** 页面 → 点击左侧 **农历节日祝福提醒** → **Run workflow** → 绿色按钮运行。

首次运行后检查日志，确认脚本正常工作。然后等着就行——每天自动跑。

> **优势**：不需要 Termux，不需要保活，不用担心清后台，换手机也无所谓。只要 GitHub 不倒闭，祝福就不会断。

---

## 定时自动运行 + 后台保活（重要！）

### Android + Termux（推荐）

安装脚本已自动配置 crontab，每天早上 8:00 运行。

**核心问题**：Android 系统会在内存不足或清空后台时杀死 Termux，导致 cron 停止。

**三步保活方案**（必须全部完成）：

#### ① 安装 Termux:Boot（开机自启）

从 [F-Droid](https://f-droid.org/packages/com.termux.boot/) 安装 Termux:Boot 应用，然后在 Termux 中执行：

```bash
mkdir -p ~/.termux/boot/
echo 'crond' > ~/.termux/boot/start-crond
chmod +x ~/.termux/boot/start-crond
```

这样每次手机重启后，cron 服务会自动启动。

#### ② 关闭电池优化

进入 Android 设置：
- 设置 → 应用 → 查看全部应用 → Termux → 电池 → **无限制**
- 同样设置 **Termux:API** 和 **Termux:Boot**

这一步最关键——电池优化是 Android 杀后台的首要原因。

#### ③ 保持通知常驻（可选但推荐）

```bash
termux-notification -t "祝福提醒" -c "后台运行中" --ongoing
```

一条常驻通知可以让 Android 认为 Termux 是"前台服务"，大幅降低被杀概率。

#### 验证是否正常

```bash
crond                 # 启动 cron
pgrep crond           # 应返回进程 ID
crontab -l            # 应看到 lunar_reminder 任务
```

手动触发一次确认：
```bash
cd ~/lunar_blessing && python3 lunar_reminder.py --check
```

### Windows / Linux

使用系统自带的任务计划：

**Windows**（任务计划程序）：
1. 打开"任务计划程序"
2. 创建基本任务 → 每天触发
3. 操作：启动程序 → `python`，参数：`lunar_reminder.py`，起始于：项目目录

**Linux**（cron）：
```bash
crontab -e
# 添加：
0 8 * * * cd /path/to/lunar_blessing && python3 lunar_reminder.py
```

---

## 自定义节日

编辑 `config.json` 中的 `lunar_festivals` 和 `solar_festivals`：

```json
{
  "lunar_festivals": [
    {"name": "春节", "month": 1, "day": 1},
    {"name": "元宵节", "month": 1, "day": 15},
    {"name": "端午节", "month": 5, "day": 5}
    // 添加更多...
  ],
  "solar_festivals": ["元旦", "冬至", "清明", "母亲节", "父亲节"]
}
```

也可以加一些你家庭特有的纪念日（如父母生日），不过生日需要你自己添加公历日期处理逻辑。

---

## 常见问题

**Q: API Key 安全吗？**
A: config.json 存储在手机私有目录中，其他应用无法访问。不要分享这个文件。

**Q: API 调用失败了怎么办？**
A: 脚本内置了备用祝福语模板，API 失败时会自动使用。

**Q: 为什么收不到通知？**
A: 检查 Android 通知权限是否给 Termux 开了，Termux:API 是否安装。

**Q: Termux 定时任务不运行？**
A: 检查：
1. `pgrep crond` 确认 cron 服务在运行
2. Android 电池优化中关闭 Termux 的限制
3. 不要在最近任务中划掉 Termux

**Q: 能不能直接发微信？**
A: 已经支持！设置 `notification_method: "wechat"`，在 `notification_uri` 填入 PushPlus Token（pushplus.plus 免费获取），祝福语会直接推送到你的微信。

---

## 运行单元测试

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 技术支持

- DeepSeek API 文档: https://platform.deepseek.com/docs
- Termux 文档: https://wiki.termux.com
- 问题反馈：直接修改脚本，代码有详细注释

---

**祝你和爸妈节日快乐！🎉**
