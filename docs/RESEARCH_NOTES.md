# 飞猫 M1 (MA803E_MB_V1.1) — 解锁自有 SIM 卡逆向研究：团队上下文

> 更新时间：2026-12-16 21:30 (Asia/Shanghai)
> 主负责人：lead；成员：simlock / obmi / simport
> 目标：回答「目前怎么逆向才能用我自己的流量卡」，并给出可执行路线；重点评估用户提出的“路径 2：OBMI 验签链漏洞/故障注入跳过 TIM1”，同时寻找成本更低的现实路径。

## 0. 结论摘要（当前已知）

- 设备是个人研究机（飞猫 M1，ASR1803，ThreadX RTOS，8MB SPI NOR `ZB25VQ64`，固件 `FM_MA803E_M1_RTA_6.0.7_20260415`，`©2025 Tencent`）。
- 已有完整 8MB 原始只读备份，并有全部 9 个 OSLO LZMA 段解包文件。
- 主系统 OSLO（`0x060000–0x2D0000`）受 `TIM1`（`0x5C0000`）RSA-2048 + SHA-256 保护；直接改代码段 → 验签失败（此前已试过全量补丁会起不来）。
- 本地 SIM 锁/卡类型检查代码在 `CODE_PL`（基址 `0x06592000`）：
  - `check_imsi_correct` = `0x0660E698`
  - `set_simlock_state` = `0x0660E70E`（两个调用点 `0x065B19AA`、`0x065B19C4`）
  - `test_cfun` 变量/函数？= `0x06606F26`（仅被 `set_simlock_state` 两个分支调用，参数 1/0）
  - 运行时状态结构 `0x06CA31C0`，byte[0] = '1'/'0'/0；另有 `0x06B6C658`、`0x06B6C668`
  - MRD `IMSILIST.bin` 文件头 `0x053CC0`，flag 在 `0x053D48`（原值 ASCII '1'，改 '0' 后 Adler-32 在 `0x050004` 需重算）
  - `AT+CSIM=10,80F2EE0{1,2,3}00` 表在 `0x0661B758`（CMCC/CT/CU 对应 80F2EE02/03/01）
  - 云侧 MQTT 相关在 `CODE_PL`；`sim_lock_state` 字符串在 p2x（约 `0x06611E9A4`? 以 0x06592000 基址换算 offset `0x01E9A4`、`0x01FD45`）；`fm_bip_mqtt`、`mqtt.flymodem.com.cn:1883`、`b87DEUYhNDY2MjA4`
  - `ENABLE_SIMLOCK` / `UNLOCK_SIMLOCK`、`AT+CLCK="PS",...` 在 `CODE_AP` offset `0x07FA3C` 附近（是 SIM PIN/phone lock，未必是当前锁）
- 云卡/飞猫卡判断接口：`GET /m_getSatae?method=fm_get_fly_card` 返回 `{"Code":200,"data":"error"}`（不是飞猫卡/失败）；`fm_get_current_support_items` 返回支持项（`web_support_imei_read_write=0`, `web_support_manual_apn_set=0`）。

## 1. 设备当前实时状态（2026-12-16 21:25 实测）

- 设备在线：`http://192.168.0.1`，USB RNDIS，主机 IP `192.168.0.100`。Web Digest 认证 admin/admin，realm="Highwmg"，`temp="asr"`。
- 当前 Flash 上运行的是 **anti-cloud 补丁**（`m1_anti_cloud_unlock.bin` 已刷入，回读 `m1_anticloud_readback.bin`）：
  - `0x0539E9`: ModelName `M1` → `M#`（破坏 MQTT topic）
  - `0x053D48`: IMSILIST flag `'1'` → `'0'`（期望解锁）
  - `0x050004`：MRD Adler-32 已重算
  - OSLO / TIM1 完全未动，可正常启动；`version_num=FM_MA803E_M#_RTA_6.0.7_20260415`
- 插的是**用户自己的中国移动实体 SIM**：
  - `ICCID=<REDACTED_ICCID>`，`MSISDN=<REDACTED_MSISDN>`，`IMEI=<REDACTED_IMEI>`
  - `sim_status=1`、`pin_status=0`、`network_name=CMCC`、`rssi=63`、`roaming=0`
  - `/fm_get_device_adv_signal_info`：`RSRP=-71dBm, RSRQ=-6dB, SINR=19dB, band=3` → **射频已注册在 LTE Band 3**
  - 但 `wan_link_status=Disconnected`、`wan_conn_status=disconnected`、`sys_mode=0`、`ipv4=NA`、`pdp_context_list[0].success=7`、`pconnnum=0`、`auto_apn` 原为 0（20:xx 已设为 1）
  - 通过 Web POST `wan` 触发拨号（`auto_apn=1,auto_apn_action=1,disconnectnetwork_action=1,disconnectnetwork=0`）后轮询 37.5s 仍无 IP、速率 0、RSRP/band 不变。
  - 读取 `wan`、`status1` 已保存：`artifacts/live_status1.xml`, `artifacts/wan_before_test.xml`。
- 待确认：当前运行时 `sim_lock_state` 是否已为 '0'？`check_imsi_correct` 返回什么？是否真的发了 `AT+CFUN=0`？为什么注册正常但数据不拨号？（可能：数据路径被另一个“非飞猫卡”策略阻断；或 `M#` 补丁副作用；或 IMSILIST flag 不是实际 state 来源；或需重新触发/重启才生效；或 APN/拨号策略。）

## 2. 关键文件路径

- 研究总结（用户提供）：`<USER_HOME>\.gemini\antigravity\brain\52005eae-ed8e-4316-9173-7845913de8d1\flymodem_m1_research_summary.md`
- 工作区（团队可写）：`<PROJECT_ROOT>\`
  - `scripts\`：本次分析脚本（按成员建子目录）
  - `artifacts\`：报告/输出（按成员文件名区分）
- 原始只读 8MB 备份：`<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\m1_orig_backup_readonly.bin`
  - SHA256 `1D64BABA20D7173166E909DEB05C7815BB13A1DE6FE020FBDC20591DD41E3CFD`
  - 其它回读/补丁镜像同目录：`m1_anticloud_readback.bin`, `m1_anti_cloud_unlock.bin`, `m1_safe_unlock_readback.bin`, `m1_signed_safe_unlock.bin`, `m1_no_eos_readback.bin`, `m1_patched_no_eos.bin`, `m1_restore_readback.bin` 等
- 解包段（9 段 OSLO + GRBI + WebUI 等）：`<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked\lzma_0x*.bin`
  - `lzma_0x1E9000.bin` = CODE_PL，load base `0x06592000`，len 654696
  - `lzma_0x10B000.bin` = CODE_AP，load base `0x063A2000`，len 849276
  - `lzma_0x173000.bin` = CODE_NT，load base `0x064A2000`，len 925964
  - `lzma_0x23A000.bin` = CODEPLB，load base `0x06772000`，len 1151636
  - `lzma_0x062000.bin` = CODE_PS，load base `0x06002000`（待确认），len 642936
  - `lzma_0x0B8000.bin` = CODEPSB, base `0x060E2000`; `0x0CF000`=CODEPSC base `0x061C2000`; `0x0F3000`=CODEPSD base `0x062C2000`
  - `lzma_0x2C1000.bin`（CODEPLB? 不，已由 0x23A000 覆盖；0x2C1000 是别的数据/代码）— 以 OSLO load table 为准
- WebUI 前端 JS：`...\flymodem-m1-research\web\`（index.js 等，含 `/m_getSatae?method=fm_get_fly_card` 调用）
- 此前会话脚本（重要线索）：`<USER_HOME>\.gemini\antigravity\brain\52005eae-ed8e-4316-9173-7845913de8d1\scratch\*.py`
  - `disasm_simlock.py`, `find_simlock_callers.py`, `check_simlock_and_lzma.py`, `disasm_cfun0.py`, `build_patch.py`, `build_safe_unlock.py`, `build_anti_cloud_unlock.py`, `audit_anti_mqtt.py`, `check_mqtt_topic.py`, `find_local_disconnect.py`, `check_boss_spawner.py`, `check_autonet.py`, `analyze_rtos.py`, `deep_dive_p2x_cfg.py`, `mrd_strings.py` 等
  - 注意：这些脚本里有若干起止地址不精确/从数据中间反汇编产生的乱码（如 `check_boss_spawner.py`、`disasm_policy_disable.py` 后半），需以正确函数入口重新分析。
- 关键字符串（来自 `prev_analyze_rtos.txt`）：
  - CODE_PL：`fm_mqtt_context_init`, `fm_mqtt_p2x_ReceiveLoop`, `sim_lock_state`, `NOT find sim_lock_state`, `sim locd state`, `flymodem_prod_mode`, `current_sim_slot`, `FM_AUTO_SIM_SWITCHE_FULL_NAME`, `lte_rate_dl/ul`, `USB_MODE`
  - CODE_AP：`fm_get_fly_card`, `fm_get_current_support_items`, `fm_set_device_lockband`, `36.33.43.27:8780/tr069`, `CWMP`, `UNLOCK_SIMLOCK`, `ENABLE_SIMLOCK`
  - CODE_NT：`VSIM` 系列（`*AVSIM`, `*ENVSIM`, `*SELECTVSIM`, `VsimFileSystem.nvm`, `VSIM_ICCID/IMSI`, MRD VSIM）
  - 域名：`mqtt.flymodem.com`, `mqtt.flymodem.com.cn`, `http://sz2.flymodem.com.cn/api/simCard/getCardKey`, `.../reportResult`, `fota.redstone.net.cn:6100`, `https://cmp-api.ctwing.cn:20164`, `https://wireless.cmonelink.com/wireless`

## 3. 启动链/分区已确认事实

- TIMH @ `0x000000`（4.5KB，`0x11FC` 字节）：magic `HMIT`（tag 字节序为反向 ASCII）。BootROM 用 OTP 公钥验 TIMH 的 RSA-2048 签名；随后 TIMH 内记录对 OBMI 做 SHA-256。
  - TIMH `0x00B4..0x00D4` = OBMI 的 SHA-256（已实测 `sha256(flash[0x6000:0x6000+0x26FEC])` 完全匹配 `a2c33c04…3d18`）。
  - OBMI 记录：flash `0x006000`，load/exec addr `0x07800000`，len `0x26FEC`，hash len `0x20`。
  - 另含 GRBI/RFBN/OPTH/UART/LTWS/TRFU/TRFW/FUSE/CIDP/TBRI/DDR1/TIM1/TIM2 等记录（具体格式待 obmi 拆解）。
- OBMI @ `0x006000–0x02CFEC`（`0x26FEC` = 159,724 B）：加载到 `0x07800000`。其内有 `[OTA]boot33`, `fotaPara`, `MRD FlashAddress Passed to CP`, `OEM Key Hash`, `BootROM OP Mode`, `lzma cpmpressed image`, `DSP decomp` 等字符串。
- OSLO @ `0x060000–0x2D0000`：
  - 入口 `0x060000` 为 `nop; ldr pc, [pc,#-4]; .word 0x06611E78`（ARM 向量/Thumb? 待确认），随后 `QSPIN`, `RTIMD`。
  - `0x0617C4`: `LOAD_TABLE_SIGN`；`0x0617F0`: `OBMunkn`；`0x06183C` 起 9 条 32B load table entry（name 16B + 4×u32）：
    - `RW_CPZ_1CODE_PS`: [0x06002000, 0x06002000, 0x00056000, 0x06002000]
    - `RW_CPZ_2CODEPSB`: [0x060E2000, 0x060E2000, 0x00017000, 0x06058000]
    - `RW_CPZ_3CODEPSC`: [0x061C2000, 0x061C2000, 0x00024000, 0x0606F000]
    - `RW_CPZ_4CODEPSD`: [0x062C2000, 0x062C2000, 0x00018000, 0x06093000]
    - `RW_CPZ_6CODE_AP`: [0x063A2000, 0x063A2000, 0x00068000, 0x060AB000]
    - `RW_CPZ_7CODE_NT`: [0x064A2000, 0x064A2000, 0x00076000, 0x06113000]
    - `RW_CPZ_8CODE_PL`: [0x06592000, 0x06592000, 0x00051000, 0x06189000]
    - `RW_CPZ_9CODEPLB`: [0x06772000, 0x06772000, 0x00087000, 0x061DA000]
    - `RW_CPZ_AREMAIN_`: [0x0688B294, 0x0689E434, 0x0000F000, 0x06261000]
    - 注：word0/what 与 word3 的语义（load addr / flash mapped addr）待确认；已知 CODE_PL 实际加载基址 0x06592000 与 word0 一致。
  - 之后 `0x061A3C..0x061BDB` 是 8B tag + 8B value（带 `0xBAD0DEAD` marker）的键值表：`CP_EXEC`, `CP_LOAD`, `IMG_END`, `BIN_SIZE`, `DSP_BEGIN/END`, `RF_ADDR_Z2/A0`, `RD_BEGIN/END`, `APN_BEGIN/END`, `FOTA_PRM_S/E`, `UPDATER_S/E`, `FOTA_PKG_S/E`, `NVM_BEGIN/END`, `F_A_START/END`, `F_B_START/END`, `DDR_RO_ADD/LEN`。具体值在原始 dump 中多为 0/0xBAD0DEAD（可能由 OBMI/TIM1 运行时填充）。
- TIM1 @ `0x5C0000`：`0x5C0038` 起 "1MIT"/"OLSO" 记录；`0x5C00A0` 附近含 `0x00060000`、`0x06000000`、`0x00350000`、`0x00270000`、`0x20` 等字段；`0x5C00B4..0x5C00D4` = OSLO 全段 SHA-256（已实测 `sha256(flash[0x060000:0x2D0000])` 匹配）。TIM1 后 `0x5C00F4` 起为 `KCNE`（ENCK?）加密/签名相关数据。
- TIM2 @ `0x5D0000`（差异版/备份?）；`0x5E0000` 有 `WFRT` 标记。
- 未签名/弱校验区：MRD `0x040000–0x05FFFF`（Adler-32 only；含 IMSILIST/ModelName/autonetflag 等）、NVM（`0x530000+` 由系统运行时改写）、`WMG88` psm.dat @ `0x590000`、WebUI @ `0x480000`、APN 表 @ `0x580000`、RFBN @ `0x520000`。
- 可能漏洞面：OBMI 在验 TIM1 前解析 MRD / FOTA 参数头 / LOAD_TABLE_SIGN 等未签名/半信任数据；也需确认 OBMI 是否使用 OSLO 内的 load table 先加载/解析再验签。

## 4. 此前实验与结论（来自脚本/镜像对比）

1. **全量 OSLO 补丁**（`m1_patched_decloud_unlock.bin`: CODE_AP TR-069→127.0.0.1, CODE_PL 限速/SIM 锁/web 开关, CODEPLB FOTA→127.0.0.1；`m1_patched_no_eos.bin` 用官方 lzma 重压）→ 改动了受 TIM1 保护区域，**未验证可启动**（按总结：不可启动/验签失败）。
2. **safe unlock**：只改 MRD 的 `IMSILIST` flag `'1'→'0'` 并重算 Adler-32（`m1_signed_safe_unlock.bin`），OSLO 不动。回读 `m1_safe_unlock_readback.bin` 显示设备启动后 NVM 区 `0x533000–0x53Cxxx` 大量改写（设备运行过）。是否成功让自有卡上网？未定论（总结说自有卡能附着 LTE Band3 并短暂获取 IPv4，但随后/或者被检测线程切 CFUN=0）。
3. **anti-cloud**：在 safe 基础上将 `ModelName.bin` 的 `M1`→`M#`（破坏 MQTT topic），当前设备运行此镜像。当前自有卡：注册正常、数据不拨号（见上）。
4. Web 侧：`max_clients` 改 10 成功；`/fm_set_device_lockband`、`/fm_get_device_adv_signal_info`、`/fm_get_device_speed_info` 可用；短信/USSD 等 duster 文件可用。
5. 物理 SIM 槽 `C023` 实测可识别外卡并附着 CMCC Band 3（此前记录 RSRP -69，现 -71，SINR 19）。

## 5. 分工与问题清单

### A. `simlock`：本地锁状态机 + 当前为何数据不通
1. 精确还原 `check_imsi_correct` / `set_simlock_state` / `0x06606F26` / `0x065B19AA` / `0x065C7B9A` / `0x06603AE8` / `0x67FCBEC` / `0x67FAAEC` 的语义与调用链。
2. 确认 0x053D48 flag 与运行时 `0x06CA31C0` 状态的关系：谁在启动时初始化 state？`set_simlock_state` 是仅云端 MQTT 调用，还是本地 IMSILIST 也调用？当前 anti-cloud 补丁下 state 是否真的变 '0'？
3. 确认“自有卡数据不拨号”的直接原因：是 `check_imsi_correct`/CFUN、`fm_get_fly_card` 门控、`M#` 副作用、APN/ISP 选择、还是云端策略？给出可验证的实验（尽量不改 Flash；优先 Web/AT/UART 观测）。
4. 找到**不改 OSLO 代码**的最小解锁路径（配置/数据/命令）；若必须改代码，列出精确 patch 点与是否可被 TIM1 验签覆盖/绕开。

### B. `obmi`：启动链/OBMI 审计与利用可行性
1. 解析 TIMH 记录（含 RSA 签名位置/长度、OBMI/GRBI/RFBN/TIM1/TIM2 的哈希/地址/长度字段、UART/FUSE/DDL 等记录）；确认 BootROM → TIMH → OBMI → TIM1 → OSLO 的完整校验顺序。
2. 反汇编/反编译 OBMI（`raw[0x6000:0x2CFEC]`，加载到 `0x07800000`；ARM 代码，入口 0x07800000 向量表），定位：`boot33`、MRD 解析、FOTA 参数头解析、`LOAD_TABLE_SIGN`/load table 解析、OSLO 解密/解压/验签调用顺序。
3. 判断用户构想：“在 OBMI 解析 MRD / FOTA 参数头 / LOAD_TABLE_SIGN 处找栈溢出/越界写，劫持执行流跳过 TIM1 验签”的可行性：
   - 哪些未签名输入在 TIM1 验签**之前**被解析/使用？数据来源可控性（CH347 可写 Flash、Adler-32 可重算）。
   - 具体可疑代码点（无长度检查的 memcpy/strcpy、长度字段、循环、off-by-one、解析状态机）。
   - 若找到候选，给出 PoC 思路（输入构造、目标控制流、绕过方式、所需硬件/调试）。
4. 评估硬件故障注入（电压/时钟 glitch、UART/DL 模式、BootROM 下载协议）可行性与每次冷启动成本；有无“一次绕过永久生效”的路径。
5. 检查 OBMI 内是否已有“工程/下载/OTA/调试”逻辑绕过验签（如 `[OTA] boot33 ota updater`、`fotaPara_2`、`Silent Reset`、`OEM Key Hash`、`BootROM OP Mode`、`DL`）。

### C. `simport`：SIM 侧 / 云端 / 接口替代路线
1. 还原 `AT+CSIM=10,80F2EE0{1,2,3}00` 的完整流程：谁发、何时发、响应如何解析、`cardType==1 (FM)` 的判定是什么。是静态标识还是挑战-响应？普通 CMCC 卡返回什么？能否用 SIM 代理/可编程卡/中间人回复期望值？需要哪些 APDU/响应（能否从固件推断或从主机侧观测）？
2. 分析 `fm_get_fly_card` 的实现（CODE_AP）及 web 侧门控；分析 `VSIM`（`*AVSIM`, `*ENVSIM`, `*SELECTVSIM`, `VsimFileSystem.nvm`, MRD VSIM）是否能配置/启用、与实体卡的关系。
3. 分析 cloud `sim_lock_state` 下发/上报、`fm_mqtt_context_init` 的 topic/clientid 构造（ModelName/M# 影响），以及 anti-cloud 补丁的实际效果与副作用；`FM_AUTO_SIM_SWITCHE_FULL_NAME`、`autonetflag.bin`、`current_sim_slot`、`flymodem_prod_mode` 的作用。
4. 查找隐藏的软件解锁面：Web duster 文件/`m_getSatae` 方法、`fm_set_device_parameters`、`UNLOCK_SIMLOCK`/`AT+CLCK`、“工程模式”、USB composition/AT-Diag 口、UART 控制台、`DL` 下载模式、`psm.dat` WMG88 配置键；列出可测试清单（不改 Flash 为前提）。
5. 给出优先级排序的替代方案（软件配置 → SIM 侧模拟 → 云端策略 → 硬件/固件利用），含成本/风险/成功概率。

### D. `lead`：
- 实时设备实验（Web/AT/UART；必要时 soft reboot 监控；不改 Flash/不刷机）；
- 维护本 CONTEXT 与最终整合报告 `artifacts\FINAL_PLAN.md`；协调冲突，验证每一条结论。

## 6. 工作规则

- **禁止**：刷写/擦除 Flash、改设备 MAC/IMEI/射频校准区（`0x040000` MRD 射频部分、`0x570000` WlanCalData）、对设备断电/短接/故障注入、重启路由器/网络设备；不要碰 192.168.0.1 的写接口做未报备的高风险改动（只读探测可做，写配置先告知 lead）。
  - 说明：MRD/ADC 校准区 `0x040000–0x04FFFF` 与 `0x570000` 属禁区；`0x050000+` 的 MRD 文件区（IMSILIST/ModelName）目前已被前面实验改过。
- 工作区写入各自隔离：`scripts\<name>\`、`artifacts\report_<name>.md`、`artifacts\<name>_*`；不要修改原始备份、不要覆盖别人的文件。
- 证据要求：地址/文件 offset、指令/字节、字符串、调用链；区分「观察」「推断」「未知」。不得把静态推断说成实测。
- 可用的分析环境：系统 Python 3.13 + capstone 5.0.7；REA 6.10.1 / Ghidra 12.2 已安装（可尝试；原始 ARM Thumb 段可能需要自建 ELF 或指定 Thumb；若耗时过高优先 capstone 定点分析）。`lzma` 标准库可用。
- 如需运行设备相关脚本，必须先读 `scripts\probe_live.py` 的登录实现（Digest 认证），仅只读/低风险。
- 时间盒：先给第一版发现（30–40 分钟内），再深挖；报告先写要点，后续补充。

## 7. 最终交付物

- `artifacts\report_simlock.md`
- `artifacts\report_obmi.md`
- `artifacts\report_alternatives.md`
- `artifacts\FINAL_PLAN.md`（lead 整合）
