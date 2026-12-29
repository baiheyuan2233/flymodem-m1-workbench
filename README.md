# flymodem-m1-workbench

<p>
  <img src="https://img.shields.io/badge/Hardware-ASR1803%20ThreadX-16181D?style=flat-square" alt="ASR1803" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-16181D?style=flat-square&logo=python&logoColor=EAE5DC" alt="Python" />
  <img src="https://img.shields.io/badge/Interface-Web%20Console%20%2B%20Scripts-16181D?style=flat-square" alt="Console" />
</p>

面向 **飞猫 M1（MA803E_MB_V1.1 / ASR1803 + ThreadX RTOS）** 便携随身设备的只读固件结构分析工具集与本地 Web 监控控制台。仓库仅收录分析脚本、前端控制台界面与脱敏研究笔记，不包含任何设备固件二进制、个人 SIM 标识符或浏览器缓存。

---

## 主要内容

1. **固件与内存段解析脚本（`scripts/`）**
   - OSLO LoadTable 解析与段基址映射（`parse_loadtable.py`, `parse_tim1.py`, `parse_tim_oslo.py`）
   - ARM/Thumb 交叉引用、字符串与调用链扫描工具（`arm_callers.py`, `bl_callers.py`, `xrefs_util.py`, `disas_util.py`）
   - SIM 状态、WebUI 路由与配置结构只读排查脚本（`scripts/simlock/`, `scripts/simport/`, `scripts/obmi/`, `scripts/research_web/`）
2. **本地 Web 监控台与工具入口（`web/m1_console.html`, `m1_enable.cmd`, `m1_watch.cmd`）**
   - 用于观察设备连接状态、频段/信号指标（RSRP/RSRQ/SINR）与网络拨号状态的本地控制面板与守护启动脚本。
3. **研究结构笔记（`docs/RESEARCH_NOTES.md`）**
   - 记录 ThreadX / OSLO 段映射、TIM1 校验边界、本地 Web API 端点与研究结论摘要（所有真实 IMEI / ICCID / MSISDN / 本机路径均已严格脱敏）。

---

## 目录结构

```text
flymodem-m1-workbench/
├── scripts/        # 分模块固件段解析、交叉引用与状态监控 Python 脚本
├── web/            # 本地 Web 状态监控控制台 (m1_console.html)
├── docs/           # 脱敏后的固件架构与逆向研究笔记
├── m1_enable.cmd   # 本地监控启用入口
└── m1_watch.cmd    # 本地状态轮询观察入口
```

---

## 免责与隐私说明

- 本仓库仅供个人自有硬件的嵌入式系统与 RTOS 架构学习研究，不包含任何专有固件镜像或绕过商业服务的密钥。
- 若在本地运行 `scripts/` 中的分析脚本，需在环境变量或配置文件中自行指向本地解包工作目录，并保留原机只读备份。
