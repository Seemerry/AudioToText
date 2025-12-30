# 音频转文本工具

一个支持多种ASR模型的音频转文本工具，支持阿里云Paraformer-v2和字节跳动豆包录音识别2.0模型。

## 功能特性

- 🎙️ **多模型支持**: 支持Paraformer-v2和豆包录音识别2.0两种ASR模型
- 👥 **说话人识别**: 可选的说话人分离功能（豆包模型支持）
- 📝 **时间轴信息**: 输出包含每个分段的精确时间戳
- 🎯 **说话人合并**: 智能合并同一说话人的连续段落，提高可读性
- 🔄 **批量处理**: 支持同时处理多个音频文件
- 🌐 **多语言支持**: 支持中文、英文等多种语言

## 安装

### 依赖要求

- Python 3.7+
- pip

### 安装步骤

1. 克隆或下载本项目

2. 安装依赖包：
```bash
pip install dashscope requests
```

## 配置

### 1. 创建配置文件

复制示例配置文件并填入您的API凭证：

```bash
cp config.example.json config.json
```

### 2. 编辑配置文件

在 `config.json` 中填入您的API密钥：

```json
{
  "dashscope": {
    "api_key": "your_dashscope_api_key_here"
  },
  "doubao": {
    "app_id": "your_doubao_app_id_here",
    "access_token": "your_doubao_access_token_here",
    "resource_id": "volc.seedasr.auc",
    "submit_endpoint": "https://openspeech.bytedance.com/api/v3/auc/bigmodel/submit",
    "query_endpoint": "https://openspeech.bytedance.com/api/v3/auc/bigmodel/query"
  }
}
```

### 获取API密钥

- **Paraformer (阿里云)**: 访问 [阿里云DashScope控制台](https://dashscope.console.aliyun.com/) 获取API Key
- **豆包 (字节跳动)**: 访问 [火山引擎控制台](https://console.volcengine.com/) 获取APP ID和Access Token

## 使用方法

### 基本用法

```bash
# 使用默认模型（豆包）转录音频
python audio_to_text.py "https://example.com/audio.mp3"

# 指定使用Paraformer模型
python audio_to_text.py "https://example.com/audio.mp3" --model paraformer

# 转录多个音频文件
python audio_to_text.py "url1.mp3" "url2.mp3" "url3.mp3"

# 启用说话人识别
python audio_to_text.py "https://example.com/audio.mp3" --speaker-info

# 指定语言提示
python audio_to_text.py "https://example.com/audio.mp3" --hints zh en
```

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `urls` | 音频URL（可传入多个） | 必填 |
| `--model` | 选择模型（paraformer/doubao） | doubao |
| `--hints` | 语言提示 | zh, en |
| `--speaker-info` | 启用说话人识别 | False |

## 输出格式

### 不启用说话人识别

```json
[
  {
    "url": "https://example.com/audio.mp3",
    "text": "完整的转录文本内容",
    "segments": [
      {
        "text": "第一句话",
        "start": 0,
        "end": 2000
      },
      {
        "text": "第二句话",
        "start": 2000,
        "end": 4500
      }
    ]
  }
]
```

### 启用说话人识别

```json
[
  {
    "url": "https://example.com/dialogue.mp3",
    "text": "发言人1： 第一句话内容。 第二句话继续。\n发言人2： 这是一个回应。 发言人1： 继续对话内容。",
    "segments": [
      {
        "text": "第一句话内容。",
        "start": 0,
        "end": 2000,
        "speaker": "1"
      },
      {
        "text": "第二句话继续。",
        "start": 2000,
        "end": 4000,
        "speaker": "1"
      },
      {
        "text": "这是一个回应。",
        "start": 4000,
        "end": 6000,
        "speaker": "2"
      }
    ]
  }
]
```

### 输出字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `url` | string | 音频文件URL |
| `text` | string | 转录文本（启用说话人时会包含"发言人X："标签） |
| `segments` | array | 分段信息数组 |
| `segments[].text` | string | 该分段的文本内容 |
| `segments[].start` | number | 开始时间（毫秒） |
| `segments[].end` | number | 结束时间（毫秒） |
| `segments[].speaker` | string | 说话人标识（仅启用说话人识别时） |

## 模型对比

| 特性 | Paraformer-v2 | 豆包录音识别2.0 |
|------|---------------|----------------|
| 提供商 | 阿里云 | 字节跳动 |
| 默认状态 | ❌ | ✅ |
| 说话人识别 | ✅ | ✅ (10人以内) |
| 多语言支持 | ✅ | ✅ |
| 实时流式 | ❌ | ❌ |
| 识别准确度 | 高 | 高 |
| 响应速度 | 快 | 快 |

## 使用示例

### 示例1：单文件转录（豆包模型）

```bash
python audio_to_text.py "https://example.com/interview.mp3"
```

**输出**:
```json
[
  {
    "url": "https://example.com/interview.mp3",
    "text": "这是一段访谈录音的转录文本...",
    "segments": [...]
  }
]
```

### 示例2：启用说话人识别

```bash
python audio_to_text.py "https://example.com/meeting.mp3" --speaker-info
```

**输出**:
```json
[
  {
    "url": "https://example.com/meeting.mp3",
    "text": "发言人1： 会议现在开始。 首先讨论项目进度。\n发言人2： 我这边已经完成了第一阶段的开发工作。\n发言人1： 很好，下面请汇报测试情况。",
    "segments": [...]
  }
]
```

### 示例3：批量处理多文件

```bash
python audio_to_text.py "pod1.mp3" "pod2.mp3" "pod3.mp3" --model paraformer
```

## 高级用法

### 处理输出结果

```python
import json

# 运行转录
result = subprocess.run(
    ['python', 'audio_to_text.py', 'audio.mp3', '--speaker-info'],
    capture_output=True,
    text=True
)

# 解析JSON输出
data = json.loads(result.stdout)

# 提取文本
for item in data:
    print(f"音频: {item['url']}")
    print(f"文本: {item['text']}")
    print(f"分段数: {len(item['segments'])}")
```

### 保存到文件

```bash
# 保存JSON输出到文件
python audio_to_text.py "audio.mp3" > result.json

# 美化输出
python audio_to_text.py "audio.mp3" | python -m json.tool > result.json
```

## 注意事项

1. **API密钥安全**
   - 不要将 `config.json` 提交到版本控制系统
   - `.gitignore` 已配置忽略该文件
   - 生产环境建议使用环境变量

2. **音频URL要求**
   - 必须是可公开访问的HTTP/HTTPS URL
   - 支持格式：MP3, WAV, OGG等
   - 建议文件大小不超过100MB

3. **说话人识别限制**
   - 豆包模型：支持最多10个说话人
   - 音频质量影响识别准确度
   - 需要使用 `--speaker-info` 参数启用

4. **性能考虑**
   - 处理时间与音频长度成正比
   - 建议单文件不超过1小时
   - 批量处理时注意API限流

5. **编码问题**
   - Windows控制台可能显示中文乱码
   - 建议使用 `> result.json` 保存到文件查看
   - 或使用支持UTF-8的终端

## 故障排除

### 问题1：配置文件不存在

```
错误: 配置文件不存在，请创建 D:\Work\Learn\Paraformer\config.json
```

**解决方法**: 复制 `config.example.json` 并填入API密钥

### 问题2：API调用失败

```
豆包模型转录失败: (状态码: 45000001)
```

**解决方法**:
- 检查API密钥是否正确
- 确认账户余额充足
- 验证网络连接正常

### 问题3：转录超时

```
豆包模型转录超时
```

**解决方法**:
- 检查音频URL是否可访问
- 尝试更短的音频文件
- 查看网络连接状况

## 项目结构

```
.
├── audio_to_text.py      # 主程序
├── config.json           # 配置文件（需自行创建）
├── config.example.json   # 配置文件示例
├── .gitignore           # Git忽略文件
├── CLAUDE.md            # Claude Code开发文档
└── README.md            # 项目说明文档
```

## 开发说明

本项目使用Python开发，主要依赖：
- `dashscope`: 阿里云DashScope SDK
- `requests`: HTTP请求库

详细开发文档请参考 [CLAUDE.md](CLAUDE.md)

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

如有问题请提交Issue。

## 更新日志

### v1.0.0 (2025-12-30)
- ✨ 初始版本发布
- ✅ 支持Paraformer-v2和豆包录音识别2.0模型
- ✅ 支持说话人识别功能
- ✅ 支持时间轴分段输出
- ✅ 支持批量处理多个音频文件
- ✅ 配置文件管理API密钥
