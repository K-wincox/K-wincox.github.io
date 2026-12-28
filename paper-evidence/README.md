# Paper Evidence　从图注检索到证据判读

**Live demo:** https://k-wincox.github.io/paper-evidence/  
**Repository scope:** public-safe demo, anonymized retrieval features, ranking tables, rubric examples, and a deterministic replay script. No paper PDFs, raw lab records, model weights, or unpublished research data are included.

**Why can a correct citation still lead to an unsupported claim?** This pilot separates figure retrieval from evidence review. The offline replay reproduces 46 target ranks across three settings. Three case studies in Chinese illustrate how to review the task itself before grading an answer.

打开 `index.html`，先做一道判断题，再查看原题的歧义、参考改写和评分依据。检索区可以切换命中标准、查看 8 道首位错题，或只看更换检索方法后退步的 2 道题。页面无需联网，论文链接供自选核查。

![图号缺失的判读题及检索方法对比](preview.png)

## 复算

```bash
python3 replay.py
```

Python 3.10 及以上，仅用标准库。运行后对照 `ranks.csv` 核查每题在三种设置下的目标名次、首位文档和并列数，再核对 `expected.json`。若任何一项不符，程序以非零状态退出。在其他目录运行也无需修改路径。

## 图注定位实验

从 Europe PMC 检索到的 84 条唯一 PMID 中，按主题和检索顺序选取 30 篇关于衰老及相关表型的研究作为便利样本。24 篇取得图注，128 段按论文与图号合并为 122 个检索单元。23 篇各有两道英文问题，另 1 篇只提供候选图号。每题指定一个目标，任务只使用图注文本。问题由已见过图注的整理者在 AI 辅助下编制，可能存在措辞偏差及其他合理答案。

| 检索条件 | 首位命中 / 46 | 前三命中 / 46 | 同篇两题均首位 / 23 | 独占首位 / 46 |
| --- | ---: | ---: | ---: | ---: |
| 词项重叠 | 28 | 36 | 9 | 22 |
| BM25 全库 | 38 | 43 | 16 | 38 |
| BM25 给定正确论文 | 41 | 45 | 18 | 41 |

全库 BM25 对比词项重叠，12 题由错变对，2 题由对变错，净增 10 题。首位命中率相差 21.7 个百分点。按论文成对重采样 10,000 次，探索性 95% 百分位区间为 8.7 至 37.0 个百分点。样本小，论文之间也可能共享研究材料，区间只描述当前样本的波动。

全库 BM25 的首位误选中，有 5 次选错论文，3 次在正确论文里选错图号。预先限定正确论文只挽回 3 题。这个对照使用答案中的论文信息，不能与开放检索混报。按首位标准退步的两道题为 B24-Q1 和 B28-Q2，目标仍在前三。

## 复算范围

- `features.json` 保留图注总词数、问题所需词项的匿名频数和去重后的查询词项编号。英文按 `[a-z0-9]+` 小写切词，图号 ID 按原始字典序重新编号。评测用的题号、来源和目标字段不参与全库相关性评分。此文件支持从特征复算排名，不支持重建全文或重新分词。
- 词项重叠按不同查询词的命中数排序。BM25 取 k1=1.2、b=0.75，采用 `ln(1+(N−df+0.5)/(df+0.5))`。限定论文时保留全库统计量。分数相同按文档 ID 排序，词项重叠共 23 题在首位并列。另报独占首位，排除靠顺序胜出的题。
- 每次配对重采样从 23 篇出题论文中有放回抽取 23 篇，始终保留同篇两题，种子为 20261214。`ranks.csv` 中的 `given_paper` 为限定论文后的名次，`_first` 为实际排首位的文档，`_ties` 为首位同分文档数。
- [评分示例](rubric.md)从另一组 14 对中文开发题中选取并改写 3 个案例。它们与 46 道定位题分开统计。初标曾由 AI 辅助完成，尚待独立双人复核。公开展示只包含改写题、书目链接和定位结果，不含论文原图、全文、模型权重或实验室记录。

## 结论的适用范围

这是检索基线与题目质检样例。没有运行大语言模型对比，没有检验读图能力或独立集泛化。下次评测应先按论文或共享研究队列留出新题，双人盲审可答性并冻结标签，再在统一预算下分别比较检索、给定证据判读与端到端回答。发布新题前逐条核对来源许可。
