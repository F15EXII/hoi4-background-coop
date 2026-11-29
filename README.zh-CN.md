# HOI4 Background Co-op

**让 AI Agent 在 Windows 后台独立客户端里，与真人本地联机玩钢铁雄心 IV。**

[English](README.md) · [验收记录](docs/VALIDATION.md) · [架构](docs/ARCHITECTURE.md)

用户使用前台客户端，Agent 使用独立 Windows 桌面中的另一份客户端，通过 MCP
读取界面并操作自己的窗口。核心价值是后台输入隔离和联机接入；目前是实验性原型，
还没有完成一场长期自主战役。

## 已实测的范围

- HOI4 1.19.5 原版，校验码 `c184`，同一台电脑。
- 不使用虚拟机、不增加第二个 Steam 账号的本地兼容方案。
- 真人巴西、Agent 德国，两名独立玩家进入私人房间并载入。
- 从 1936 年 1 月 1 日推进至 1 月 2 日，游戏面板显示双方日期同步。
- 游戏联机面板观察到 59、127 ms 两个延迟样本；这不包含模型思考和工具操作耗时。

尚未验证：长时间稳定性、完整战役、自主打赢苏联、其他版本和大型模组。
本地兼容方案不能据此宣称能够加入普通 Steam 公网好友房。

原始集成在 DSH 中测试。公开包抽取了其中的通用后台操作层，重新包装为独立 MCP
服务；公开包通过离线检查，不把原型的实机结果冒充为新机器的一键安装验收。

## 安装与使用

需要 Windows x64、Python 3.11+、你自己的游戏安装、能够运行双实例的内存，以及
一个 MCP 客户端。完整命令见 [英文说明](README.md)。

```powershell
git clone https://github.com/F15EXII/hoi4-background-coop.git
cd hoi4-background-coop
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[ocr]"
```

本地双实例使用外部 steamemu 兼容库；本仓库只提供源码补丁和构建说明，不捆绑
游戏、SDK、DLL、编译器或第三方源码树。参见 [补丁说明](patches/README.md)。

构建兼容库后，`scripts/prepare-clients.ps1` 会在一个新目录中准备两份客户端，
配置独立用户数据目录。游戏资产目录使用 junction，因此依赖原游戏安装；不要
通过这些链接修改资产，更新游戏后应重新准备客户端。

```powershell
.\scripts\prepare-clients.ps1 `
  -GameDirectory 'C:\path\to\Hearts of Iron IV' `
  -OutputDirectory 'C:\hoi4-coop' `
  -CompatibilityDll 'C:\path\to\built\steam_api64.dll'
$env:HOI4_COOP_CONFIG = 'C:\hoi4-coop\agent-config.json'
.\.venv\Scripts\python.exe -m hoi4_background_coop launch
```

用户自己打开 `C:\hoi4-coop\host\game\hoi4.exe` 并建房。将
[MCP 配置示例](examples/mcp.config.json) 接入你的 Agent，让它通过自己的界面填房间号、
选择国家并准备。依次核对两名玩家、双方国家、推进日期同步；不能仅靠进程存在或
服务器 ID 非零判定联机成功。

## 包含与不包含的能力

提供 GUI 工具：状态、启动、正常关闭、OCR/图像观察、点击、拖拽、滚轮、文本输入、
少量菜单键与短步骤批处理。输入只绑定配置中的独立游戏路径和私有桌面。

不提供游戏控制台作弊、内存写入、隐藏敌国情报、全套科研/生产/军队语义工具，
也不捆绑 QQ 机器人、人设和私人记忆。Agent 的任务续跑、预算和会话压缩由宿主实现；
仓库提供[通用交接约定](examples/agent-instructions.md)。

私有桌面是输入隔离，不是安全沙箱。游戏仍消耗本机 CPU/GPU，后台输入还可能受到
DPI、窗口布局、弹窗及游戏更新影响。模型的感知与决策速度仍是主要瓶颈。

## 与已有项目的关系

[HOI4-Live-Tools](https://github.com/klimPaskov/HOI4-Live-Tools) 已经提供广泛的游戏操作能力，
也在开发陪玩；[hoi4-agent-harness](https://github.com/Xocas12/hoi4-agent-harness) 探索时钟控制、
快速反应层和成本管理。我们的发布重点是 Windows 后台独立玩家与真人联机的适配，
后续应优先评估复用这些项目，而不是重复堆砌游戏工具。

原始代码采用 MIT；第三方组件保留各自许可，详见 [NOTICE.md](NOTICE.md)。
