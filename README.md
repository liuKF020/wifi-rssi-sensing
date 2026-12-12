# 基于 WiFi RSSI 的室内人体检测

## English summary

This undergraduate course project explores indoor occupancy and activity recognition using WiFi signal strength from a phone hotspot and a laptop. Five recordings were collected in one room in May 2026. Within the same recordings, random forest accuracy was 87.3% for occupancy and 75.4% for activity recognition. However, mean RSSI alone retained 98.7% of the occupancy accuracy (86.2% versus 87.3%), while removing the mean reduced balanced accuracy to 50%, exactly the majority baseline. The detector therefore relied mainly on absolute signal level rather than RSSI variation in this dataset. Random overlapping and buffered splits produced identical occupancy predictions, so overlap did not inflate this particular result. In a four-fold occupied-recording holdout check, activity accuracy fell to 33.2%. Because there is only one empty recording, generalization to a new empty room cannot be tested with this dataset.

## 项目背景与时间线

本项目尝试利用手机热点与笔记本电脑之间的 WiFi 信号强度（RSSI），判断房间内是否有人，并区分无人、静坐和走动三种状态。

原始数据采集于 **2026 年 5 月 31 日**，用于本科课程项目。**2026 年 12 月**整理本仓库时，基于这五组记录修正了时间窗口处理，补充了带时间间隔的分块验证、特征消融和错误分析。下文结果对应整理后的分析版本。

原课程项目由刘凯峰、田景文合作完成。我主要负责实验设计和代码编写，队友负责课程报告的起草与修改。

## 实验设置与数据

实验使用手机的 2.4 GHz 热点作为发射端，Windows 笔记本电脑作为接收端，两者相距约 5 米。每种场景采集一次，每次约 5 分钟。

| 文件 | 场景 | 原始记录数 | 三分类标签 |
| --- | --- | ---: | --- |
| `rssi_empty.txt` | 空房间 | 529 | 无人 |
| `rssi_1sit.txt` | 单人在收发连线上静坐 | 532 | 静坐 |
| `rssi_1sit_far.txt` | 单人在远离收发连线处静坐 | 532 | 静坐 |
| `rssi_1walk.txt` | 单人走动 | 532 | 走动 |
| `rssi_2walk.txt` | 双人走动 | 532 | 走动 |

数据位于 `data/raw/`，共 2,657 条。每行包含日期、时间和以 dBm 为单位的 RSSI。二分类将四组有人场景合并为“有人”。

![五组原始 RSSI 记录](results/recordings.png)

图中保留了所有采样点，阴影标记前 30 秒。实际平均采样率约为 1.77 Hz，时间戳精度为整秒，同一秒内可能包含多个采样点。

## 数据处理与特征

以每组首条时间戳为起点，保留相对时间位于 `[30, 300)` 秒的全部采样点。窗口覆盖 15 个记录秒，每隔 5 秒开始一个窗口，共得到 260 个窗口。原课程分析使用固定 30 个采样点作为窗口，这次改为根据记录时间切分。

每个窗口提取 12 个特征。

| 特征组 | 内容 |
| --- | --- |
| 均值 | RSSI 平均值 |
| 时域波动 | 样本标准差、极差、相邻差值绝对值的均值与样本标准差、四分位距、超过 2 dB 和 3 dB 的跳变次数、相邻差值符号位的变化次数 |
| 频域 | 三组非直流频谱功率占比 |

时域特征使用全部原始采样点。频域计算先对每秒内的 RSSI 求均值，形成 1 Hz 序列，减去均值后进行 FFT。三个频段分别使用第 1 至 2、第 3 至 5、第 6 至 7 个非直流频率索引，频率间隔为 1/15 Hz。常量序列的三个占比均设为零。

## 评估方法

比较多数类基线、随机森林和 RBF 核 SVM。随机森林使用 200 棵树、最大深度 8，随机种子为 42。SVM 的标准化仅在各训练折中拟合。

| 方法 | 划分方式 | 窗口数 |
| --- | --- | ---: |
| `blocked` | 对每条记录的窗口起点分为五个连续块，依次作为测试集。训练窗口与测试区间之间至少相隔 15 秒 | 260 |
| `random` | 对重叠窗口进行随机分层五折划分，训练与测试可能共享原始采样点，用于对照 | 260 |
| `disjoint` | 使用互不重叠的窗口，再进行随机分层五折划分 | 90 |

`blocked` 中训练集可以包含测试区间之前和之后的片段。测试检查了时间隔离，并验证每个窗口恰好进入一次测试集。

![不同验证方法下的宏平均 F1](results/validation.png)

不同方法会改变训练样本，`disjoint` 还减少了样本量，因此图中差异无法单独归因于采样点共享。在本数据上，允许重叠的 `random` 与带时间隔离的 `blocked` 对二分类随机森林给出了完全相同的 260 个逐窗口预测。这说明允许重叠没有抬高本次二分类结果，但不能据此推断重叠窗口在其他数据上也不会造成泄漏。

### 留出整段录音

为了检查模型是否能迁移到一段未参与训练的录音，补充了按录音留出的随机森林评估。由于空房间只有一段录音，若将它留作测试，训练集将完全没有“无人”样本，因此无法进行完整的五折 leave-one-recording-out。这里只依次留出四段“有人”录音；二分类结果只能解释为**新有人录音的召回率**，不能解释为新环境下的完整准确率或特异度。

| 特征 | 四段有人录音的合并召回率 | 远离收发连线静坐召回率 | 留出录音的活动三分类准确率 |
| --- | ---: | ---: | ---: |
| 全部 12 维 | 77.9% | 11.5% | 33.2% |
| 只用均值 | 73.6% | 0.0% | 31.2% |
| 去掉均值 | 99.5% | 100.0% | 15.9% |

“去掉均值”的二分类召回率很高并不表示模型更好：这些测试集全部是“有人”，模型几乎始终预测“有人”即可取得高分，却没有新的空房间可用于检查误报。更有信息量的是活动分类从录音内 `blocked` 的 75.4% 降至留出录音的 33.2%，且完整特征在远离收发连线的静坐录音上仅识别出 6/52 个窗口。这表明当前结果主要描述同一次录音内部的区分能力，尚不能支持跨录音、跨房间泛化。

## 结果与错误分析

以下指标汇总随机森林在 `blocked` 五折验证中的全部折外预测，使用完整 12 维特征。

| 任务 | 准确率 | 平衡准确率 | 宏平均 F1 | 各类别召回率 |
| --- | ---: | ---: | ---: | --- |
| 有人 / 无人 | 87.3% | 91.3% | 0.835 | 无人 98.1%，有人 84.6% |
| 无人 / 静坐 / 走动 | 75.4% | 79.2% | 0.749 | 无人 98.1%，静坐 54.8%，走动 84.6% |

![三分类特征消融与逐场景预测](results/activity.png)

二分类中，只使用均值便取得 86.2% 准确率，保留了完整 12 维特征 87.3% 准确率的 98.7%；去除均值后准确率为 80.0%，平衡准确率为 50.0%，与始终预测“有人”的多数类基线完全相同。因此，在这批录音内，这个检测器本质上主要利用绝对信号强度，而没有从 RSSI 波动特征中获得可见的二分类增益。

三分类中，完整特征正确分类了 260 个窗口中的 196 个。仅使用均值时正确分类 192 个，去除均值后为 125 个。模型在这批记录上同样明显依赖平均信号强度。

远离收发连线静坐时，52 个窗口中只有 20 个被正确分类，另外 32 个被判为空房间，占全部 64 个三分类错误的一半。

二分类中，始终预测“有人”即可取得 80% 准确率。去除均值后的随机森林也将所有窗口预测为有人，其平衡准确率为 50%。因此结果表同时给出平衡准确率、宏平均 F1 和各类别召回率。

## 局限

每种场景只有一次采集，场景标签与记录本身的差异混杂。留出录音实验显示活动三分类准确率降至 33.2%，但由于空房间只有一次采集，本设计无法测试对新空房间的泛化，也无法区分均值差异究竟来自人体遮挡还是录音之间的设备位置、干扰或其他 session 漂移。跨日期、跨房间和新参与者条件下的效果仍待验证。

相邻测试窗口之间仍有相关性，260 个窗口不能视为 260 次独立采集。整秒时间戳也限制了对采样间隔的精确分析。静坐检测、特别是远离收发连线的静坐检测，是当前实验中的主要短板。

## 复现

已在 Python 3.13.9 下运行。进入仓库根目录，在虚拟环境中依次执行以下命令。

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m src.evaluate
python -m src.plot
python -m src.plot_overview
```

分析直接读取已归档数据。`src.evaluate` 会重新生成三个 CSV，绘图命令会重新生成图片。

- [汇总指标](results/metrics.csv)包含任务、划分方式、模型、特征组合及评价指标。
- [逐窗口预测](results/predictions.csv)包含场景、折编号、窗口起点、真实标签和预测标签。
- [留出录音结果](results/recording_holdout.csv)包含四段合法的有人录音留出折、各折预测分布及合并结果。
- [采集脚本](scripts/collect_rssi.ps1)沿用原项目的 Windows `netsh` 轮询方式。整理版通过了语法检查，尚未进行新的硬件采集验证。

## 目录

| 路径 | 内容 |
| --- | --- |
| `data/raw/` | 五组原始采集数据 |
| `src/windows.py` | 按时间切分窗口和带间隔的分块划分 |
| `src/evaluate.py` | 特征提取、模型评估和消融实验 |
| `src/plot.py` | 特征消融与逐场景预测图 |
| `src/plot_overview.py` | 原始记录图与验证方法对比图 |
| `scripts/` | Windows RSSI 采集脚本 |
| `tests/` | 时间隔离检查 |
| `results/` | 指标、逐窗口预测和图表 |
