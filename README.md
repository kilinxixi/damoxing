# 全国劳动法规问答助手

面向普通职工的全国层级劳动法规检索与问答应用。当前知识库包括带薪年休假规定，以及劳动合同订立、试用期、变更、解除和终止等法规全文。系统按条款检索并展示正文、条款名称和官方来源；配置 DashScope 后，由 ModelScope-Agent 根据命中的法规依据组织回答。

> 本项目用于课程学习与资料查询，不构成法律意见。法规适用可能取决于个人事实、地区规定及资料更新情况；重要事项请核对官方原文或咨询当地人社部门。

## 功能

- [√] 将四部全国层级法规按条款切分并建立本地检索。
- [√] 检索结果显示法规名称、条款、资料类型、核验日期和官方链接。
- [√] 聊天过程中简要显示本地检索、Agent 工具调用和模型生成进度。
- [√] 使用 ModelScope-Agent（MS-Agent）自定义工具检索法规，并由 DashScope 模型生成有依据的回答。
- [√] 尚未配置 API Key 时，仍可运行 Streamlit 并查看本地召回条款。
- [√] 无相关检索结果时，不调用模型编造答案。

## 当前资料范围

1. 《职工带薪年休假条例》（国务院令第514号）。
2. 《企业职工带薪年休假实施办法》（人力资源和社会保障部令第1号）。
3. 《中华人民共和国劳动合同法》（2012年12月28日修正文本，98条）。
4. 《中华人民共和国劳动合同法实施条例》（国务院令第535号，38条）。

法规原文按条款保存在 [`data/knowledge/`](data/knowledge/)。资料类型、来源链接和核验日期写在每份文件的元数据中。劳动合同法文件收录官方页面提供的完整文本；回答仍只依据本次检索到的条款。官方解释/问答只会在确认发布主体、原始链接和日期后纳入；当前没有把未经核验的二手问答当作依据。

## 技术栈

| 层次 | 技术 | 用途 |
|---|---|---|
| 前端 | Streamlit | 问答界面和引用展示 |
| 智能体 | ModelScope-Agent / MS-Agent 1.7.0 | 工具调用和回答编排 |
| SDK 兼容 | OpenAI Python SDK 2.x | 与 MS-Agent 的 HTTP 客户端接口保持兼容 |
| 模型服务 | DashScope，默认模型 `qwen-plus` | 依据检索条款生成回答 |
| 检索 | 本地条款级 BM25 风格词项排序 | 不依赖 API Key 的法规检索 |

首版采用轻量词项检索，不是向量语义检索；其局限和后续升级方向见[架构设计](docs/架构设计.md)。

## 环境与运行

要求 Python 3.10+。生成回答需要联网访问 DashScope；仅检索预览不需要 API Key。

### Windows PowerShell

```powershell
cd D:\workspace\agent
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

编辑本地 `.env`，填入自己申请的 DashScope 密钥：

```dotenv
DASHSCOPE_API_KEY=你的密钥
MODEL_NAME=qwen-plus
```

`.env` 已在 `.gitignore` 中。
应用会优先读取项目根目录的 `.env`，避免旧的系统环境变量覆盖刚更新的本地配置。

启动：

```powershell
streamlit run app.py
```

打开终端显示的本地地址。输入“试用期最长可以约定多久”或“未休年休假工资如何计算”可预览检索条款；配置密钥后，系统才会请求 ModelScope-Agent 生成答案。
应用介绍、操作提示和模型回答均使用简体中文；项目配置已关闭 Streamlit 首次启动时的英文邮箱提示。

## 测试

```powershell
pytest -q
python -m eval.run_evaluation --top-k 4
```

自动化测试覆盖 165 条法规分块、劳动合同和年休假问题检索、无关问题无结果处理和输入校验。离线检索评测使用 `eval/evaluation_set.json` 中的固定问题集，逐题显示目标条款和 Top-k 召回结果，并计算 Recall@k、HitRate@k、MRR@k 和范围外问题无结果准确率；不调用 DashScope，也不需要 API Key。Recall@k 按问题宏平均，每道范围内问题先计算其目标条款的召回比例，再对问题取平均。

## 目录结构

```text
agent/
├── .streamlit/
│   └── config.toml              # Streamlit 蓝白主题与页面配置
├── agents/
│   ├── agent.yaml                 # MS-Agent 与 DashScope 配置
│   ├── ms_agent_adapter.py       # SDK 调用适配
│   └── plugins/labor_law.py      # ModelScope-Agent 劳动法规检索工具
├── data/knowledge/               # 官方法规原文与来源说明
├── docs/                         # 架构、提案、演示和 AI 披露
├── eval/                         # 固定检索评测集与离线评测脚本
├── knowledge/                    # 条款解析和本地检索
├── tests/                        # 离线测试
├── app.py                        # Streamlit 入口
├── .env.example
└── requirements.txt
```

## 已知限制与后续计划

- 当前仅纳入四部全国层级法规；不包含地方细则、完整劳动争议处理流程或个案判断。
- 检索使用 BM25 风格词项排序，可能漏掉同义表达；后续可用评测集比较关键词、向量和混合检索。
- 官方解释/问答待核验来源后再添加，避免把非官方内容误标为依据。
- 在线模型功能依赖本机有效的 DashScope API Key 和网络；离线自动化测试不调用模型。密钥只在本地 `.env` 配置

## 项目文档

- [立项提案](docs/立项提案.md)
- [架构设计](docs/架构设计.md)
- [演示答辩大纲](docs/演示答辩大纲.md)
- [AI 协作披露](docs/AI协作披露.md)

## 参考资料

- [中国政府网：《职工带薪年休假条例》](https://www.gov.cn/flfg/2007-12/16/content_835527.htm)
- [中国政府网：《企业职工带薪年休假实施办法》](https://www.gov.cn/zhengce/2022-08/31/content_5711300.htm)
- [国家市场监督管理总局：《中华人民共和国劳动合同法》](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_0abfdd261c03417b949df19d869add8d.html)
- [中国政府网：《中华人民共和国劳动合同法实施条例》](https://www.gov.cn/zwgk/2008-09/19/content_1099470.htm)
- [MS-Agent 官方文档：Python SDK](https://ms-agent-en.readthedocs.io/en/latest/get-started/python-sdk.html)
- [MS-Agent 官方文档：自定义工具](https://ms-agent-en.readthedocs.io/en/latest/core/tools.html)
