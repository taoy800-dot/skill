# Codex Skills 收藏

本仓库集中保存已安装的 Codex Skill 包，原始目录结构和配套文件尽量保持不变。

## 自制 Skills

| Skill | 目录 | 版本 | 说明 |
| --- | --- | --- | --- |
| 超级剪辑 | [`skills/chaoji-jianji`](./chaoji-jianji) | 1.3.0 | 产品宣传片的剪辑手册：拆对标视频、阶段闸门、开头钩子、气口精剪、审美增强（运镜预算、缓动、去 AI 味、手机可读）、用代码出画面、每秒质检。版本记录见 [`CHANGELOG.md`](./chaoji-jianji/CHANGELOG.md)，标签 `chaoji-jianji/v<版本号>` |

## 已收录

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

## 在 Codex 中安装

将要使用的单个 Skill 文件夹复制到 `%USERPROFILE%\.codex\skills\`，重启 Codex 后生效。AiToEarn 内置 Skills 位于 `skills/aitoearn/<skill-name>`，可单独复制其中任意 Skill 文件夹。

## 尚未找到的条目

- **Hyperperformers**：此前请求安装的同名项目没有出现在本机 Skill 目录中，目前也无法确认对应的 Codex `SKILL.md` 来源，因此没有用其他项目冒名替代。提供准确链接后可补入。
