# Codex Skills 收藏

本仓库集中保存已安装的 Codex Skill 包，原始目录结构和配套文件尽量保持不变。

## 自制 Skills

| Skill | 目录 | 版本 | 说明 |
| --- | --- | --- | --- |
| 超级剪辑 | [`skills/chaoji-jianji`](./chaoji-jianji) | 1.4.0 | 产品宣传片的剪辑手册：拆对标视频、阶段闸门、开头钩子、气口精剪、审美增强（运镜预算、缓动、去 AI 味、手机可读）、用代码出画面、每秒质检。版本记录见 [`CHANGELOG.md`](./chaoji-jianji/CHANGELOG.md)，标签 `chaoji-jianji/v<版本号>` |
| 发前预测 | [`skills/faqian-yuce`](./faqian-yuce) | 1.0.0 | 发布前用 100 个虚拟观众只看开头，预测 2 秒跳出率和 5 秒留存，指出开头哪一格在丢人；用自己后台数据校准，发前封存、发后核对。版本记录见 [`CHANGELOG.md`](./faqian-yuce/CHANGELOG.md)，标签 `faqian-yuce/v<版本号>` |

## 已收录

### 动画风格（低成本做绘本、科普小动画）

| Skill | 目录 | 用途 | 许可证 | 在哪能跑 |
| --- | --- | --- | --- | --- |
| papercraft 立体纸雕 | [`skills/papercraft`](./papercraft) | 任意场景做成立体书纸雕 3D 小世界，可交互、可出动画；纯代码不用生图 | MIT，可商用 | claude.ai、Claude Code |
| lemo-animi 定格动画 | [`skills/lemo-animi`](./lemo-animi) | 一句话生成定格动画短片，8 种手工材质 | **CC BY-NC 4.0 非商业**；公司宣传、广告、带货要另买授权 | Mac 的 Claude Code，需装好并登录 Codex（生图） |

### 审美类（设计与动效）

超级剪辑 1.3.0 起引用这些包。各目录内 `UPSTREAM.md` 写明来源、提交号、许可证和删减范围。

| Skill | 目录 | 用途 | 许可证 | 来源 |
| --- | --- | --- | --- | --- |
| UI/UX Pro Max | [`skills/ui-ux-pro-max`](./ui-ux-pro-max) | 风格、配色、字体、动效数据库，一条命令生成设计系统 | MIT | nextlevelbuilder/ui-ux-pro-max-skill |
| Taste Skill | [`skills/taste-skill`](./taste-skill) | 反 AI 味的整体设计判断 | MIT | Leonxlnx/taste-skill |
| Impeccable | [`skills/impeccable`](./impeccable) | 设计评审、打磨、加强 / 收敛等命令 | Apache-2.0 | pbakaus/impeccable |
| Frontend Design | [`skills/frontend-design`](./frontend-design) | Anthropic 官方：有主张的前端视觉 | Apache-2.0 | anthropics/skills |
| Canvas Design | [`skills/canvas-design`](./canvas-design) | Anthropic 官方：海报、静态主视觉 | Apache-2.0 | anthropics/skills |
| Theme Factory | [`skills/theme-factory`](./theme-factory) | Anthropic 官方：10 套配色字体主题 | Apache-2.0 | anthropics/skills |
| 花叔 Design | [`skills/huashu-design`](./huashu-design) | HTML 设计与动画、三方向门、运镜体系、导出 MP4 | MIT | alchaincyf/huashu-design |
| Video Shotcraft | [`skills/video-shotcraft`](./video-shotcraft) | 电影感产品视频的镜头配方和审美判例 | Apache-2.0 | Vincentwei1021/video-shotcraft |
| Emil Kowalski | [`skills/emilkowalski`](./emilkowalski) | 动效手感：缓动、时长、动效评审 | MIT | emilkowalski/skills |

### 本机安装包

| Skill | 目录 |
| --- | --- |
| Agent Reach | [`skills/agent-reach`](./agent-reach) |
| Copywriting | [`skills/copywriting`](./copywriting) |
| MediaCrawler Easy | [`skills/media-crawler-easy`](./media-crawler-easy) |
| MoneyPrinterTurbo Video | [`skills/moneyprinterturbo-video`](./moneyprinterturbo-video) |
| pyVideoTrans | [`skills/pyvideotrans`](./pyvideotrans) |
| HyperFrames | [`skills/hyperframes`](./hyperframes) |
| HyperFrames Animation | [`skills/hyperframes-animation`](./hyperframes-animation) |
| HyperFrames Audio | [`skills/hyperframes-audio`](./hyperframes-audio) |
| HyperFrames CLI | [`skills/hyperframes-cli`](./hyperframes-cli) |
| HyperFrames Core | [`skills/hyperframes-core`](./hyperframes-core) |
| HyperFrames Creative | [`skills/hyperframes-creative`](./hyperframes-creative) |
| HyperFrames Keyframes | [`skills/hyperframes-keyframes`](./hyperframes-keyframes) |
| HyperFrames Registry | [`skills/hyperframes-registry`](./hyperframes-registry) |
| Remotion Best Practices | [`skills/remotion-best-practices`](./remotion-best-practices) |

### AiToEarn 内置 Skills

已从 [yikart/AiToEarn](https://github.com/yikart/AiToEarn) 收录其 AI Agent 内置的 13 个 Skills，见 [`skills/aitoearn`](./aitoearn)。AiToEarn 上游 MIT 许可保存在该目录中：analyzing-videos、composing-videos、crawling-social-media、editing-images、editing-videos、extracting-thumbnails、generating-drama-recaps、generating-images、generating-videos、managing-content、removing-subtitles、transferring-video-styles、translating-videos。

## MediaCrawler 上游依赖

[`skills/media-crawler-easy/MediaCrawler`](./media-crawler-easy/MediaCrawler) 是指向 [NanmiCoder/MediaCrawler](https://github.com/NanmiCoder/MediaCrawler) 的 Git 子模块。MediaCrawler 上游采用非商用学习许可；其代码没有复制进本仓库提交。克隆本仓库后，用以下命令取回子模块：

```powershell
git submodule update --init --recursive
```

## Skill 图谱

全部 skill 的关系图、各自解决什么问题、调用次数和待办，见 `tools/我的skill图谱.html`（由 `tools/skill_map.py` 根据 `tools/图谱数据.json`、各 skill 的 CHANGELOG 和使用日志仓库里的 `skill调用记录.csv` 生成）。用了、改了或新收了 skill 后重新生成。

## 在 Claude 中使用（主要）

### 1. claude.ai 网页 / App（最省事）

不用装任何东西。在对话里直接说要做什么，Claude 会从本仓库拉最新版来用：

- 「用超级剪辑拆这个视频」（附上视频）
- 「按超级剪辑做一条 XX 产品的 60 秒宣传片」
- 「用 impeccable 审一下这一版，挑出最难看的三处」
- 「用 ui-ux-pro-max 给这个产品定一套配色和字体」
- 「用 video-shotcraft 的镜头配方设计开场」

把超级剪辑装成账号里的 skill，所有对话都能自动用上：在对话里让 Claude 打包 `chaoji-jianji.skill`，在文件卡片上保存（需要组织允许）。其余审美类的包体积较大，留在仓库里按需调用即可。

### 2. Claude Code（Mac）

首次安装（用链接而不是复制，以后只需更新仓库）：

```bash
cd ~ && git clone https://github.com/taoy800-dot/skill.git
mkdir -p ~/.claude/skills
for s in chaoji-jianji faqian-yuce papercraft lemo-animi ui-ux-pro-max taste-skill impeccable frontend-design canvas-design theme-factory huashu-design video-shotcraft emilkowalski; do
  ln -s ~/skill/skills/$s ~/.claude/skills/$s
done
```

重启 Claude Code 后，直接说「用超级剪辑……」即可调用。

### 3. Claude Code（Windows，文件放 E 盘）

C 盘空间紧张，所以仓库放在 E 盘，再用目录联接挂到用户目录，不占 C 盘空间。在 cmd 中执行：

```bat
git clone https://github.com/taoy800-dot/skill.git E:\skill
mkdir %USERPROFILE%\.claude\skills
for %s in (chaoji-jianji faqian-yuce papercraft lemo-animi ui-ux-pro-max taste-skill impeccable frontend-design canvas-design theme-factory huashu-design video-shotcraft emilkowalski) do mklink /J "%USERPROFILE%\.claude\skills\%s" "E:\skill\skills\%s"
```

重启 Claude Code 后生效。

### 更新

| 环境 | 命令 |
| --- | --- |
| Mac | `cd ~/skill && git pull` |
| Windows | `cd /d E:\skill && git pull` |
| claude.ai | 自动使用仓库最新版；账号里装的超级剪辑需要重新打包保存一次 |

### 什么时候用哪个

不用记：超级剪辑第 2C 节和 `chaoji-jianji/references/审美蒸馏-设计与动效.md` 第 11 节有对照表，Claude 会按场景自己调用。

| 场景 | 调用 |
| --- | --- |
| 剪辑全流程（拆片、分镜、出画面、质检） | 超级剪辑 |
| 发布前测开头留不留得住人、预测 2 秒跳出率 | 发前预测 |
| 立体书纸雕风格的互动绘本、3D 小世界 | papercraft |
| 黏土、羊毛毡等定格动画小短片（非商业） | lemo-animi |
| 定风格、配色、字体 | ui-ux-pro-max、theme-factory |
| 镜头设计 | video-shotcraft |
| HTML 动画节奏、运镜 | huashu-design |
| 审片挑毛病、加强 / 收敛 | impeccable |
| 动效手感（缓动、时长） | emilkowalski |
| 封面、海报 | canvas-design |
| 去 AI 味的整体判断 | taste-skill、frontend-design |

### 费用提醒

- 以上包本身都免费（MIT / Apache-2.0，可商用）；超级剪辑的出片流程（网页逐帧截图 + ffmpeg）也免费。
- **Remotion**（video-shotcraft 的视频工程用到）：个人和 3 人以内的公司免费；4 人及以上（含承包商、创始人）商用需购买公司许可，详见 [remotion.dev 许可说明](https://www.remotion.dev/docs/license/pricing)。只看镜头配方和审美规则不涉及。
- 配置了自己的 API 密钥才会花钱的可选功能：花叔的配音（豆包语音）、AI 审片（火山方舟）；video-shotcraft 的一键发布（Upload-Post）。不配密钥就不会调用。

## 在 Codex 中安装

将要使用的单个 Skill 文件夹复制到 `%USERPROFILE%\.codex\skills\`，重启 Codex 后生效。AiToEarn 内置 Skills 位于 `skills/aitoearn/<skill-name>`，可单独复制其中任意 Skill 文件夹。

## 尚未找到的条目

- **Hyperperformers**：此前请求安装的同名项目没有出现在本机 Skill 目录中，目前也无法确认对应的 Codex `SKILL.md` 来源，因此没有用其他项目冒名替代。提供准确链接后可补入。
