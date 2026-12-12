# WorldWeaver

[English](README.md) · **简体中文**

*主角离开了，故事里的世界仍在继续。*

**WorldWeaver 是一个能生成故事专属 Skill 的根 Skill。** 给它一份创作简报、世界设定和角色关系，它会为这部作品生成规划、写作与续写、审读三项本地 Skill，供后续章节反复使用。

公开仓库只包含通用根 Skill、参考方法和工具。你的故事素材、专属 Skill、章节正文和审稿记录都保留在本地。

阿林离镇期间，镇议会表决通过了停渡的决定。读者亲眼看过那场表决。阿林回到镇上，只看见一座空码头。他会直奔议事厅，还是坐下来等下一班船？

关键在于**阿林什么时候知道了停渡的事**。事情发生、人物知情、读者得知，可能分属三个不同的时刻。

## 快速开始

需要能读取项目文件的 AI 编程助手（如 Codex）和 Python 3.9 或以上版本。脚本只使用标准库。

```sh
git clone https://github.com/yfge/WorldWeaver.git
cd WorldWeaver
```

用 Codex 打开克隆后的项目。[AGENTS.md](AGENTS.md) 指向唯一的[根 Skill](skills/worldweaver/SKILL.md)。如果使用其他助手，请先让它读取这个入口。以下命令都从仓库根目录运行。

### 1. 从故事资料生成专属 Skill

把简报放在 `books/<story-id>/sources/r1/brief.md`，也可以直接在会话里提供。用自己的故事标识替换下面的 `river-town`。

> 请用 WorldWeaver 从我的简报生成 river-town 的第一版专属 Skill。把简报存入该书的 sources/r1 目录，区分已确定的世界规则、人物各自的认知和未来计划。分别生成规划、写作与续写、审读 Skill，核对三项绑定后停下，先不写正文。

AI 负责将故事资料转化为这本书特有的写作方法。比如，只有亲历表决的人知道投票过程，这条限制在三个阶段有不同用法。

| 本地生成的 Skill | 在本书中的用法 |
| --- | --- |
| `plan-<story-id>` | 安排阿林何时接触告示，谁有理由隐瞒表决结果。 |
| `write-<story-id>` | 从上一章的实际结尾接起，只让阿林依据自己见过或听过的事行动。 |
| `review-<story-id>` | 逐句追查阿林的判断依据，指出哪里把读者知道的事提前写进了他的记忆。 |

生成结果保存在 `books/<story-id>/skills/v1/`。三项 Skill 共用一份 `sources.md`。打包工具核对文件并记录哈希，`active-skills.json` 指向新任务默认使用的版本。详见[派生流程](skills/worldweaver/references/derive.md)。

### 2. 绑定一个写作任务

> 为 river-town 创建 first-draft 任务，绑定当前版本。先使用规划 Skill 安排第一场冲突，再使用写作 Skill 写出开篇，最后用审读 Skill 核对人物知情时间。将正文与审读意见分开。

已创建的任务通过 `books/<story-id>/runs/<run-id>/book-skill-binding.json` 继续使用原版本。创作方向变化时生成新版本，日常剧情进展记入续写交接。默认的 [.gitignore](.gitignore) 排除了整个 `books/`，请另行备份私人作品。

### 也可以只试写一场戏

可以在新会话中试试这个提示词。

> 独立试写一个约 500 字的场景。读者已经看过镇议会表决停渡，阿林当时不在镇上，现在刚走到空码头。全程用阿林的视角，让他眼前能观察到的一件事改变他的下一步决定。正文之后单列他知道什么、猜到了什么，还有哪个问题没解决。试写与已有作品分开保存。

续写时，指定底稿版本、已经确认的最后一章和本次要写的范围。如果有续写交接，也一并提供。只想审读时，可以要求先列出伏笔原文与后文呼应的位置，给出修改建议，保留正文原样。

## 动手检查一次连续性

本地工具只依赖 Python 3.9 及以上版本的标准库。在项目根目录用同一个终端按顺序执行以下命令，适用于 Bash、Zsh 等兼容 POSIX 的 Shell。示例只在临时目录里生成文件，不调用模型。

### 1. 记下发生过的事

分章正文用 Markdown 保存，连续性记录单独放在 JSONL 文件里。每条记录引用的原句必须能在对应章节中唯一定位。

```sh
tool=skills/worldweaver/scripts/continuity.py
demo=$(mktemp -d)
mkdir "$demo/chapters"
printf '%s\n' '# 表决' '' '镇议会表决通过了停渡的决定。' > "$demo/chapters/0001.md"
printf '%s\n' '# 码头' '' '阿林在行李箱上坐了下来。' '阿林读完了停渡告示。' > "$demo/chapters/0002.md"
cat > "$demo/continuity.jsonl" <<'JSONL'
{"id":"vote","chapter":1,"kind":"world","quote":"镇议会表决通过了停渡的决定。","summary":"镇议会决定停渡。"}
{"id":"notice","chapter":2,"kind":"know","who":"阿林","quote":"阿林读完了停渡告示。","summary":"阿林知道渡船停运了。"}
JSONL
```

### 2. 比较前后两个时刻

```sh
python3 -B "$tool" context "$demo/chapters" --through 2 --line 3 --ledger "$demo/continuity.jsonl" --who 阿林
python3 -B "$tool" context "$demo/chapters" --through 2 --ledger "$demo/continuity.jsonl" --who 阿林
python3 -B "$tool" audit "$demo/chapters" --ledger "$demo/continuity.jsonl"
```

第一次查到第二章第 3 行，返回的 `notes` 为空。再往后读一行，第二次查询就会返回 `notice`。阿林读了告示，知道渡船停运了。至于谁投了赞成票，正文仍然没有给他知情的依据。

### 3. 故意写错一段回忆

加上第三章，让阿林声称自己早就知道停渡的事。

```sh
printf '%s\n' '# 后来' '' '议会表决那天，阿林就已经知道要停渡了。' > "$demo/chapters/0003.md"
cat >> "$demo/continuity.jsonl" <<'JSONL'
{"id":"memory","chapter":3,"kind":"recall","who":"阿林","ref":"notice","at":"vote","quote":"议会表决那天，阿林就已经知道要停渡了。","summary":"阿林自称表决时就知道要停渡。"}
JSONL
python3 -B "$tool" audit "$demo/chapters" --ledger "$demo/continuity.jsonl"
```

最后一条命令**应该报错**，提示 `unavailable at vote`。这段回忆指向第一章的表决，引用的知情依据却来自第二章的告示。修稿前，先查正文里有没有更早的消息来源。

## 用在长篇创作中

| 任务 | 需要追踪的内容 |
| --- | --- |
| 规划下一场戏 | 主角离开期间，其他人物做了什么。将可能的变化与已经发生的事实分开记录。 |
| 回收伏笔 | 找到最初的原文，判断这次重现改变了谁的选择、关系或代价。 |
| 审读修订稿 | 从被改动的事实追到依赖它的后续场景。独立盲读时只提供正文。 |
| 换会话续写 | 留下底稿版本、已核对到哪一章、尚未兑现的承诺，以及各人物仍无从得知的事。 |

[连续性与取舍](skills/worldweaver/references/continuity.md) 介绍了 `belief`、`use`、`thread` 和 `close` 等记录类型。[世界观察](skills/worldweaver/references/world-observation.md) 说明如何推演场外事件，再选择值得写进正文的部分。

## 核对合订本

运行 `python3 -B skills/worldweaver/scripts/assemble_local.py RUN_DIR`，将 `RUN_DIR` 换成包含 `manifest.json` 和 `chapters/` 的目录。默认只检查章序、文件哈希和重新合成的全文。需要另存副本时，使用 `--out` 指定原目录之外的新文件路径。

该命令支持 `local_novel_continuation_manifest.v1` 和 `local_novel_revision.v1`。 其他清单格式需使用对应的校验工具。

以下命令使用独立样例运行测试。

```sh
python3 -B -m unittest discover -s skills/worldweaver/scripts -v
```

## 检查能证明什么

作者或 AI 需要先找出值得核对的叙述并记录依据。程序负责检查已登记的引文、引用关系、人物身份和文本先后。倒叙中的真实时间、漏记的事实、伏笔回收是否自然，仍需编辑判断。合稿哈希一致可以确认版本，读者是否愿意追下去还要看真实反馈。

## 许可证

[MIT](LICENSE) · Copyright © 2026 yfge
