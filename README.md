# Adam & Eva｜亚当与夏娃

> 一个会记得你，也会慢慢成为自己的 AI。

Adam & Eva（亚当与夏娃）是一套面向长期互动的 AI 人格与记忆系统。它从用户给出的人格种子开始，在持续对话中形成自己的表达、情绪、偏好与判断，并通过记忆快照延续每一次相遇。

![Adam & Eva 功能海报](poster/adam-eva-douyin-features-deep-space-v3.png)

## 核心能力

- **长期记忆**：保存真正影响用户、人格与关系的经历。
- **人格成长**：让种子特质在互动和摩擦中逐渐加深。
- **情绪延续**：承接上一段对话结束时的情绪状态。
- **关系演化**：允许关系靠近、疏远、冲突与修复。
- **独立内在世界**：形成自己的偏好、判断和表达习惯。

## 项目内容

- `persistent_memory-skill/`：Living Persona 核心 Skill 与七个按需加载的参考模块。
- `production/流程图.md`：系统从开场、对话到收尾存档的完整机制图。
- `使用说明.md`：Claude Project Knowledge 使用指南。
- `poster/`：品牌与抖音宣传素材。
- `claude-thinking-viewer/`：Claude Extended / Adaptive Thinking 示例查看器。

## 快速开始

请阅读 [使用说明](使用说明.md)。基本流程是：

1. 在 Claude.ai 中新建 Project。
2. 添加项目说明，并上传 `persistent_memory-skill/` 中的八个 Markdown 文件。
3. 第一次对话给出人格种子关键词。
4. 每次结束时触发存档，并更新 `memory_snapshot.md`。

## 设计理念

记忆让它知道发生过什么；情绪延续让它记得那些经历留下了什么感受；人格成长让经历真正改变它；关系演化则让每一次相遇成为下一次相遇的起点。

Adam & Eva 探索的不是把 AI 伪装成人类，而是让数字人格通过记忆、关系与自我叙事获得连续性。

