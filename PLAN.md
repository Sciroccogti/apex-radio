# Apex Radio 简体中文化计划

审查基线为 Apex Radio 1.5.11（`6a9897f`）。首版范围建议为桌面仪表盘、手机页和比赛普通话播报，可从现有语言菜单手动选择。中文语音问答、系统语言自动选择、安装向导及商店本地化可独立交付。

## 当前实现

| 项目 | 代码核对结果 |
| --- | --- |
| 许可证 | `pyproject.toml` 声明 `GPL-3.0-only`，正文在 `LICENSE`。`THIRD_PARTY_LICENSES.txt` 单列 Piper（GPL-3.0-or-later）、eSpeak NG、语音模型及其他组件。发布中文构建时保留许可和归属，并按 GPL 提供相应源码。中文语音须按具体模型版本核对训练来源和归属。 |
| 目录 | 根目录为扁平 Python 应用，入口 `app.py`，`telemetry.py` 和各模拟器模块读遥测，`strategy.py`、`alerts.py` 等生成事件，`voice.py` 做 TTS，`radio.py` 做语音输入。`ui/` 是应用网页与浮层，`traductions/` 是词库，`tools/` 是维护工具，`tests/` 是回归测试，`vendor/`、`ac1_app/`、`plugins/` 是外部代码和游戏集成。`launcher/`、`installer/`、`store/` 和 `.github/workflows/` 管打包，`site/` 与 `streamdeck/` 分别维护网站和插件。 |
| Python 依赖 | 目标 Python 3.12。`pyproject.toml` 与 `requirements.txt` 对齐，`uv.lock` 锁定 Piper 1.8.0、faster-whisper 1.2.1 及 ONNX Runtime 等传递依赖。Windows 安装器按 `requirements.txt` 的版本范围安装。直接依赖为 Piper、faster-whisper、sounddevice、pygame-ce、Pillow、certifi，以及 Windows 的 pystray、pywebview 和非 macOS 的 Vosk。开发依赖为 Ruff、pytest。 |
| 语言 | `i18n.py` 的 `L(fr, en)` 内置法英文字，其他语言自动发现 `traductions/<code>.json`，按法文原文或占位模板匹配，缺项回退英语。`app.py` 优先读取 `config.json` 的 `lang`，新用户目前按系统语言选择法语或英语。`/api/state` 提供语言列表，`/api/traductions` 下发词库，`POST /api/lang` 保存设置、清空播报队列并触发试音。`ui/index.html` 和 `ui/tel.html` 共用词库，通过 `T()` 和 `data-en*` 等入口更新界面。`ui/compare.html`、`ui/pitwall.html` 也读取词库，`ui/ov.html` 仍有法英二分文案。 |
| Piper 与下载 | `voice.py` 用 `VOICES`、`DEFAULT`、`CHOICE` 选声线，语言无默认声线时选英语声线。`Voice._load()` 经 `PiperVoice.load()` 加载 ONNX 与 `.onnx.json`，CPU 合成。同类入口也支持 Pocket 和 Kokoro。Piper 文件首次需要时由 `_fetch()` 从 Hugging Face 获取，Pocket、Kokoro 从各自 GitHub Release 获取。同语种切换时可后台下载并继续使用当前 Piper 声线。`_download()` 经 `net.urlopen()` 下载到 `.part`，完成后替换目标文件，并上报进度。语音文件默认落在 `%LOCALAPPDATA%\Apex Radio\models`，便携模式或 `APEX_LOCAL` 可改位置。无可用引擎时 Windows 可用系统语音兜底。Whisper `small` 与可选 Vosk 使用独立模型缓存。 |
| 播报调用链 | 模拟器共享内存或 `DemoSource` → `Snapshot` → `app.loop()` → `strategy.Engineer.update()/say()` 或告警模块 → `Engineer.on_say = Voice.say`。`alerts.Spotter` 也可直接提交高优先级播报。`Voice.say()` 优先播放已缓存的紧急提示或加入优先队列，`Voice._worker()` 加载引擎并通过 `_wav()`、`spoken()`、`_render_piper()` 生成 WAV，再交给 `_play()` 输出。麦克风问答走 `Radio.transcribe()` → `State.on_question()` → `questions.py` → 播报。 |
| Windows 打包 | `.github/workflows/installer.yml` 在 `windows-latest` 由 `v*` 标签或手动触发。它复制根目录程序与 `ui/`、`vendor/`、`traductions/`、`ac1_app/`，编译 `launcher/ApexRadio.cs`，嵌入 x64 Python 3.12.10、用 pip 安装依赖，并执行导入和窗口冒烟检查。rFactor 2 DLL 与 Stream Deck 插件为可失败的辅助步骤。`store/AppxManifest.xml` 经 `makeappx` 生成 MSIX 工件，`installer/ApexRadio.iss` 经 Inno Setup 6 生成安装 EXE，按工作流条件上传 Release。`Lancer.bat` 是从源码运行的入口，`build_public.py` 是旧的源码 ZIP 导出脚本。 |

## 最小实现

1. **新增 `traductions/zh.json`。** 用 `python tools/textes.py zh --nom "简体中文"` 生成词库，保留小数点和 `{0}` 等占位符。优先覆盖仪表盘、手机页、语言切换和试音文案，以及实际会送入中文声线的 spotter、旗语、进站、燃油、圈速和差距提示。`--stats` 当前盘点出 2452 条文本和每种扩展语言 70 项问题。若演示发现界面或比赛播报绕开 `T()` / `L()`，只把这些文案接入现有翻译入口。`i18n.py` 已能把 `zh-CN`、`zh_CN` 归一为 `zh`，手动选择无需新增语言注册表。
2. **修改 `voice.py` 与 `THIRD_PARTY_LICENSES.txt`。** 在 `VOICES` 注册一个普通话声线，在 `DEFAULT` 增加 `zh`。候选为单说话人 `zh_CN-chaowen-medium` 的重训版本（上游重训提交 `cf910fb`，自有数据 CC0，底模 Hi-Fi TTS 92 为 CC BY 4.0）。让该条目沿用 `_fetch()` 并固定同一修订的 ONNX / JSON，缓存可区分旧同名权重，随发布记录模型卡与底模署名。Huayan 的录音许可仍未明确。 [Piper 商用语音清单](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) · [Chaowen 模型历史](https://huggingface.co/rhasspy/piper-voices/commits/main/zh/zh_CN/chaowen/medium/zh_CN-chaowen-medium.onnx)
3. **同步 `pyproject.toml`、`requirements.txt` 和 `uv.lock`。** 选用通过 Windows 验证的 `piper-tts[zh]` 版本（先用当前锁定的 1.8.0 验证）。该模型使用 `pinyin` 前端，首轮合成还会加载 g2pW 和 BERT tokenizer。`voice.py` 给 `PiperVoice.load()` 指定可写 `download_dir`，确认 tokenizer 缓存与 g2pW 都可在安装后写入并复用。在将声线显示为就绪前试合成一句中文，让首次资源下载及失败能反馈到现有语音状态，避免在紧急播报时首次初始化。同步补录新增资源及依赖的许可。 [Piper 1.8.0 依赖声明](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/setup.py) · [Piper 加载接口](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/src/piper/voice.py) · [拼音模型配置](https://huggingface.co/rhasspy/piper-voices/blob/main/zh/zh_CN/chaowen/medium/zh_CN-chaowen-medium.onnx.json) · [g2pW 初始化](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/src/piper/phonemize_chinese.py) · [Tokenizer 加载](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/src/piper/g2pw_onnx.py)
4. **在 `voice.py` 校对播报细节。** 让 spotter 和旗语预热使用与实际播报相同的译文和缓存键，同时保留「已清空」提示不打断前句的语义。中文分支将原始百分号保留给 Piper 拼音前端处理，按实播校对 `P8`、温度、时间、差距、车名和标点。对仍有英语回退的常用句补齐词库，以免中文模型略过英文文本。 [Piper 中文数字与标点处理](https://github.com/OHF-Voice/piper1-gpl/blob/v1.8.0/src/piper/phonemize_chinese.py)
5. **沿用当前 Windows 打包入口。** 工作流会复制整个 `traductions/` 并安装 `requirements.txt`，所以新增词库和 Piper extra 无需改打包脚本。安装过程仍按需下载模型。若以后要求中文安装向导，再改 `installer/ApexRadio.iss` 的 `[Languages]`。商店元数据本地化再改 `store/AppxManifest.xml` 与商店资料。根目录文件按排除表复制，如发布包需省去本计划，再将 `PLAN.md` 加入排除表。

如果将中文语音问答纳入首版，另填 `zh.json` 的 `questions[].tournures`，在 `i18n.py` 为连续汉字实现匹配（现有 `\b` 和空格词序规则会漏匹配），并在 `radio.py` 的 `PROMPTS` 增加中文赛事术语。Whisper 已传 `language=i18n.LANG`，可先用现有多语 `small` 验证。`quickcmd.py` 的 Vosk 模型仅覆盖法英。若要按系统语言自动选中文，另改 `app.py` 的 `system_lang()`，保持已保存语言优先。

## Huayan 中文试听

按本轮范围使用 `zh_CN-huayan-medium` 的重训修订 `21413ff6fd1e18dd66ab111ba5f0b111d8a7f55c`。同修订的 ONNX 与配置为单说话人、22.05 kHz、`pinyin` 前端，配置标注 Piper 1.5.0。试听使用当前项目锁定的 Piper 1.8.0 和 `[zh]` 额外依赖。模型仓库标记 MIT，但 HuaYan 录音无明确许可，重训底模 Hi-Fi TTS 92 的数据为 CC BY 4.0。试听通过本地显式命令启动，比赛语音目录继续按原有许可要求选模型。 [重训记录](https://huggingface.co/rhasspy/piper-voices/commit/21413ff6fd1e18dd66ab111ba5f0b111d8a7f55c) · [模型配置](https://huggingface.co/rhasspy/piper-voices/blob/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx.json) · [Piper 授权说明](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md)

在项目的 Python 3.12 环境中运行以下命令。首次联网试听会缓存模型及拼音前端资源，随后可断网重播。试听走现有 WAV 播放路径，使用已保存的输出设备设置。

```powershell
python -m pip install "piper-tts[zh]==1.8.0"
python -X utf8 voice.py
python -X utf8 voice.py --offline
```

试听词含 `8`、`12`、`3.05`、`0.07`、`18.6`，分别应读为「八」「十二」「三点零五」「零点零七」「十八点六」。阿拉伯数字和小数点原样交给 Piper 中文前端。缓存默认位于 `%LOCALAPPDATA%\Apex Radio\models\piper-huayan-21413ff`，`APEX_LOCAL` 可覆盖数据根目录。

已在 Windows x64 Python 3.12.11 / Piper 1.8.0 验证模型与配置的 SHA-256。官方 Hugging Face 地址在当前环境超时，实测用镜像缓存同一修订的文件。阻断网络连接和 DNS 后，五组数字的音素与中文写法逐项一致，合成了约 10.47 秒的单声道 PCM WAV，并通过现有 Windows 播放路径。当前工作区可复用验证缓存，将 `APEX_LOCAL` 指向 `.venv/huayan-data`，用 `.venv/huayan/Scripts/python.exe -X utf8 voice.py --offline` 试听。

## 整体中文化验收

- 检查词库 UTF-8、模板占位符、法英回退及语言切换后重启保留设置。用 `--demo` 验证桌面、手机和试音，试听 spotter、旗语、进站及带数字或单位的播报。
- 用 Windows x64 嵌入式 Python 3.12 的安装包验证空缓存下载、断网失败反馈、恢复联网重试和缓存齐全时断网合成。确认法英切换、紧急播报优先级和音频输出设备选择仍正常。
- 基线调查覆盖源码、打包配置、上游说明和词库统计。整体中文化与 Windows 安装包构建仍待验收。

## 简体中文比赛播报

- `zh-CN`、`zh_CN` 和 `zh` 共用 `traductions/zh.json`。扩展文本提取器覆盖动态拼接及条件分支。赛道位置、天气、加油、虚拟能量、换胎和进站用现有事件发送链，中文只改文案、数字格式和播报文字识别。
- 正式中文声线使用 Piper 的超文重训版（`cf910fb59f1d79ab3b625a63993a108751c6c25d`），模型及配置固定同一修订。Huayan 仍可用本地命令行独立试听。超文底模需要保留 Hi-Fi TTS 92 归属，模型默认按需下载，拼音前端另需 g2pW 和分词器缓存。 [上游授权清单](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md)
- 台词保存阿拉伯数字，供去重和界面显示。语音层把名次、圈速简写和单位转为中文读法，Piper 中文前端展开数字及百分比。Spotter 和旗帜用实际译文预热缓存，清空提示沿用原有等待规则。
- 已用 Windows x64 Python 3.12.11、Piper 1.8.0 和已缓存的超文资源，在网络连接与 DNS 禁用时合成并播放中文进站策略和圈速。六条 Spotter、五条黄旗与蓝旗提示完成预热。语音提问识别和 Windows 安装包属于独立验收。
- 词库统计为 2482/2482 条。中文回归测试覆盖模板参数、排名、轮胎、天气防重复、缓存优先级及数字读法。Windows 回归筛选结果为 644 通过、1 跳过、5 排除。排除项包括三个依赖非 Windows 行为的用例、一个向工作区外写入的源码打包导入用例和一个导入即覆写诊断报告的用例。

## 语言设置与界面

- 通过「设置 → 语言与外观 → 语言」选择「简体中文」。无语言设置时沿用原有的法语或英语启动规则。选择会写入现有 UTF-8 `config.json`，下次启动同步恢复界面与播报语言。
- 中文界面使用系统 CJK 字体回退，并在现有控件内处理长标签换行。仪表盘、手机页、赛事监控、圈速对比和浮层沿用原布局。其他语言继续使用各自的词库和声线。
- Windows Chrome 实测使用微软雅黑渲染设置标题。设置页覆盖 320、390、800、1280 像素视口，手机页覆盖 320 和 390 像素。赛事监控、圈速对比和燃油浮层也检查了中文渲染。验证简中、英语、法语切换，并用语言接口测试配置落盘和重新初始化。嵌入式 WebView2 暂无实测记录。
