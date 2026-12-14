from __future__ import annotations

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from agents.ms_agent_adapter import ask_agent
from knowledge.retriever import search_legal_chunks

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env", override=True)

st.set_page_config(
    page_title="劳动法专业知识库问答助手",
    page_icon="📚",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.title("劳动法专业知识库问答助手", icon=":material/menu_book:")
st.caption("面向普通职工｜查询全国劳动法规｜回答附法规条款与官方来源")
with st.container(border=True):
    st.subheader("助手介绍")
    st.markdown(
        "输入劳动法规相关问题，系统会先检索条款，再整理回答并展示出处。"
        "当前知识库涵盖带薪年休假，以及劳动合同订立、试用期、变更、解除和终止等主题。"
    )
    st.markdown(
        "**使用范围：**全国层级法规资料查询。"
        "**暂不覆盖：**地方细则及需要结合个人证据判断的劳动争议个案。"
    )
    st.markdown("**回答语言：**简体中文。")
st.info(
    "免责声明：本助手仅用于学习和信息查询，不构成法律意见。"
    "法规适用可能受具体事实、地方规范及政策更新影响，"
    "重要事项请核对官方原文或咨询当地人社部门。"
)

with st.sidebar:
    st.subheader("知识库范围")
    st.write(
        "《职工带薪年休假条例》《企业职工带薪年休假实施办法》"
        "《中华人民共和国劳动合同法》《中华人民共和国劳动合同法实施条例》"
    )
    st.write("检索方式：本地条款级关键词相关性排序。")
    st.write(
        "回答生成：" + ("已配置模型服务" if os.getenv("DASHSCOPE_API_KEY") else "尚未配置模型服务")
    )
    st.caption("页面文案和模型回答均以简体中文呈现。")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("查看检索依据"):
                for source in message["sources"]:
                    st.markdown(
                        f"**{source['citation']}** · {source['document_type']}  \n"
                        f"{source['text']}  \n"
                        f"[官方来源]({source['source_url']})"
                    )

question = st.chat_input("请输入劳动法规问题，例如：试用期最长可以约定多久？")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.status("正在检索法规并准备回答…", expanded=True) as progress:
                results = search_legal_chunks(question)
                st.write(
                    f"① 本地法规预检索：命中 {len(results)} 条依据"
                    if results
                    else "① 本地法规预检索：未命中相关条款"
                )
                if not results:
                    answer = (
                        "当前知识库没有检索到足够相关的劳动法规条款，"
                        "因此我不能据此给出结论。请核对问题范围或查阅官方法规原文。"
                    )
                    progress.update(
                        label="未检索到相关条款，已停止后续调用",
                        state="complete",
                        expanded=False,
                    )
                elif not os.getenv("DASHSCOPE_API_KEY"):
                    answer = (
                        "本地法规检索已运行。配置 DashScope API Key 后，系统才能生成自然语言回答。"
                        "下方展示本次召回的条款，暂不将条款片段冒充为完整法律结论。"
                    )
                    progress.update(
                        label=f"本地检索完成（命中 {len(results)} 条）；未调用模型",
                        state="complete",
                        expanded=False,
                    )
                else:
                    st.write(
                        "② 调用路径：ModelScope-Agent → `search_labor_law` → DashScope"
                    )
                    try:
                        answer = ask_agent(
                            "请使用简体中文回答。先调用法规检索工具，仅依据检索结果作答；"
                            "不要输出英文解释。"
                            f"\n用户问题：{question}"
                        )
                    except Exception:
                        progress.update(
                            label="模型调用失败，请查看下方错误提示",
                            state="error",
                            expanded=True,
                        )
                        raise
                    progress.update(
                        label=f"回答生成完成（本地预检索命中 {len(results)} 条）",
                        state="complete",
                        expanded=False,
                    )

            st.markdown(answer)
            if results:
                with st.expander("查看本地检索到的法规依据", expanded=True):
                    for source in results:
                        st.markdown(
                            f"**{source['citation']}** · {source['document_type']}  \n"
                            f"{source['text']}  \n"
                            f"[官方来源]({source['source_url']})"
                        )
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "sources": results,
                }
            )
        except Exception as exc:
            st.error(f"处理失败：{exc}")
