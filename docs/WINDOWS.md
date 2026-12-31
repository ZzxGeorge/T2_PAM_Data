# 给 Windows 端 Codex ｜ 64 号 T2 · 2026-12-28 · P1 v1

> 本页是 [P1 v1 交接包](../data/T2_64_P1_20261228_v1.zip) 内的文档。文中的文件路径和命令均以解压后的 `T2_64_P1_20261228_v1/` 为起点。首次使用请先看[接收步骤](../README.md)。

请先核对交付，再实现观测数据读取、时间键关联和缺失状态测试。这个版本只有实机观测和质量记录，不能用它训练或评估有监督 PAM。请保留原始列和精确纳秒，将需要 Linux 端补采的字段交给用户。由用户决定后续接口、训练和传递范围。

## 验证

解压到单独目录，进入含本文件的目录。在已有 Python 3.9+、NumPy 的环境里运行 `python -B verify.py`，无需 ROS。校验脚本只读取本目录。应得到 A、B、C 三行统计以及 PASS。`manifest.json` 记录除清单自身之外各文件的相对路径、字节数、SHA-256。压缩包另有同名 `.zip.sha256` 供传输核对。Windows PowerShell 可用 `Get-FileHash .\T2_64_P1_20261228_v1.zip -Algorithm SHA256`。

先读 [质量报告](REPORT.md)。summary.json `summary.json` 给出场次、视觉计数和疑似误选数，inventory.json `inventory.json` 为 Linux 原始场次统计。A 是静止基线，B 是移球和遮挡，C 是盘带现场。每个场次的 `capture.json` 保留原 MCAP 摘要和选定视觉配置。图像和完整原包只留在 Linux。本包不含人像、机器人登录信息、可执行控制程序或训练标签。

## 时间和关联

- CSV 为 UTF-8、逗号分隔，第一行列名给出实际顺序。用 `(session_id, source_stamp_ns)` 关联同一源帧。所有 `*_ns` 读作有符号 64 位整数或十进制字符串，包括 JSON。先做整数差再转秒，避免 Excel、浮点数或 JavaScript Number 截断纳秒。
- `frame_id` 是本场四路消息的源戳并集从 1 排序的行号。`image_ordinal` 只计真实图像，也是从 1 开始。C 第 1 行只有视觉结果，末行只有图像。禁止将四列按行号直接拼接。`t_s` 相对首张图像源戳，允许负值。`*_bag_ns`、`bag_s` 是录包时间。手柄、LowState、第二路里程计只有录包时间。没有曝光时钟映射，不构造 `t_exp_ns`。
- 读入空单元格时标为缺失。保留原报文中的零。`issues` 非空的行单独处理。完整行中 `visible=0` 表示相机没有有效球测量，发布的零坐标不能作为观测。`visible=1` 表示有输出，仍可能选错。不能拿它当成 `detected` 标签。

## 每场文件

| 文件 | 语义与字段 |
|---|---|
| `frame_audit.csv` | 包含 `bag_check/frames.csv` 的字段及派生列。`*_count` 为同戳包数，`state` 区分 incomplete 未配齐、no_box 无球候选、unselected 有候选但没通过筛选、single 或 multi 有测量且单框或多框。`selected_index` 是原对象数组从 0 开始的索引。图像为 544×448。像素从左上向右、向下。观测顺序为 `[u_px,v_px,ln_w,ln_h]`，中心取两端平均，宽高是 xmax−xmin、ymax−ymin，取自然对数，未加 1。仅完整且有测量的行给出这四个派生列 |
| `bag_check/candidates.csv` | 全部后处理 Ball 候选，保留原数组下标与顺序，`confidence` 量纲 0–100，`projection_x/y/z` 为本体系投影，单位 m。原始候选经过筛选后选取最高分，平分取首项。没有候选的帧在主表中查 |
| `frame_audit.csv` 中的发布量 | `ball_x/y` 为本体 X 前、Y 左，含补偿，单位 m。`ball_score` 为选中候选分数除以 100。`expected_*` 来自候选复选。`camera_x/y/z` 为光心原点的前、左、上坐标，单位 m。`cam_minus_image_bag_ms` 比较相机输出和原图的入包时刻。`camera_minus_source_ms` 为输出入包时刻减源戳，两者都不能替代推理或消费延迟 |
| `geometry.csv` | 只含完整且输出有效的行。`head_*_m` 与 `roll/pitch/yaw_deg` 来自检测携带的同步头姿，角度为度，旋转 ZYX。`calc_*_m` 为复算 XY 与 FLU。`*_error_mm` 为相对发布坐标的欧氏差。`interp_*` 比较输入头姿插值和检测所用姿态 |
| `segments.csv`、`review.csv` | 前者按完整性、可见位连续分组，区间首末行均含。后者是稀疏人工画面备注。`suspect_hand` 与 `suspect_background` 标记疑似误选，`observation` 为观察笔记。无备注表示未标记，不能解释成正确 |
| `bag_check/head_pose.csv` | `stream` 为 head_pose_stamped 或 t_head2base。位置 m，四元数顺序 w,x,y,z。前者是输入，后者为转发。`state/image_alignment.csv` 给出左右邻帧与最近时间差，`state/pose_pairs.csv` 比较同戳头姿。正时间差表示头姿较晚 |
| `bag_check/low_state.csv` | IMU 的 rpy、gyro 和串联关节 0、1、16、17、18 的 q、dq。暂按头 yaw、pitch、腰 pitch、roll、yaw，顺序、单位和 IMU 轴向待确认。录包时间不作采样时刻 |
| `low_state_raw.npz` | 实机本体字段子集。`bag_ns[N]` int64。`rpy,gyro,acc[N,3]` float32，按 roll/pitch/yaw 或 x/y/z。`serial_`、`parallel_` 各自含 `q,dq,tau_est[N,31]` float32，`temperature,mode[N,31]` int8，`lost[N,31]` uint32，`reserve[N,31,2]` uint32。各通道沿用消息顺序，不做插值。mode 为电机字段，不能判断整机模式 |
| 各 JSON | `bag_check/report.json` 为消息结构核验，`vision_summary.json` 为时间和几何分布，`state/summary.json` 为头姿及本体统计，`motor_summary.json` 为低层字段统计。相机内参顺序 fx、fy、cx、cy，单位像素。`camera.extrin` 给出相机光学系到头部的齐次变换，平移 m。配置球半径 0.105 m，实测半径未知 |

C 另有 手柄和里程计说明 `C/motion/README.md`。`C/event_windows.csv` 比较同一 Y 组合键事件与三种图像或视觉时间。`C/yaw_windows.csv` 在图像源戳左闭右开的区间中取里程计头戳，给出首末展开角差。模式、消费与动作因果均未标注。

## 读取示例

```python
import csv
from pathlib import Path
import numpy as np

run = Path("C")
with (run / "frame_audit.csv").open(encoding="utf-8", newline="") as f:
    all_rows = list(csv.DictReader(f))
observed = [r for r in all_rows if not r["issues"] and r["visible"] == "1"]
source_ns = np.array([int(r["source_stamp_ns"]) for r in observed], dtype=np.int64)
boxes = np.array([[float(r[k]) for k in ("u_px", "v_px", "ln_w", "ln_h")]
                  for r in observed], dtype=np.float32)
assert boxes.shape == (834, 4)
with np.load(run / "low_state_raw.npz", allow_pickle=False) as low:
    assert low["serial_q"].shape == (14781, 31)
```

请保留 `all_rows` 和 `review.csv` 用于质量诊断。缺少同步动捕、本体源戳和 Motion 逐拍遥测，当前不提供 `phi`、`residual`、`detected`、`residual_mask` 或监督样本划分。
