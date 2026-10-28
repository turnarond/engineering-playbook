# SylixOS API 手册 卷 03：同步与 IPC

> 状态：**已定稿**（2026-09-05，doclint 复核通过）。锚定快照：SylixOS 3.9 / Longwing，2026-09-24 仓库快照（与 03-同步互斥与IPC设计同快照）。
> 本卷对应 `docs/03-设计/03-同步互斥与IPC设计.md`（下称 **03 篇**），行为语义深挖一律引用其 §3（流程）、§4（决策 D1~D12）、§6（工程化与坑）。
> 源码根 `R = arm64base/libsylixos/SylixOS`；条目"实现：文件:行"的行号为 **tools/文档事实库/data/api_registry.csv** 记录的 API 定义入口行（doclint 基准），少数补充引用按"文件:行"直接给出。

## 卷首

### 0.1 本卷收录清单与归属决策

**收录总数：115 条** = 事实库 `vol=3` 全量 **115 条**（含 Spin 13；数量核对基准，doclint 不自动核对数量）。分类已修正：`API_Spin*` 归 Spin/vol3，`API_Spipe*` 归 Pipe/vol6，不再与 SPI 总线族混收。

| 族（registry 名） | registry vol | 收录数 | 核心对象 | 代表文件 |
|---|---|---|---|---|
| SemaphoreC | 3 | 13 | 计数信号量（Event SEMC） | kernel/interface/SemaphoreC*.c |
| SemaphoreB | 3 | 13 | 二值信号量（SemB，可带简单消息） | kernel/interface/SemaphoreB*.c |
| SemaphoreM | 3 | 7 | 互斥信号量（PIP/PCP/DELETE_SAFE） | kernel/interface/SemaphoreM*.c |
| SemaphoreRW | 3 | 6 | 读写信号量（读者-写者） | kernel/interface/SemaphoreRW*.c |
| Semaphore | 3 | 8 | 通用分发（按句柄类号转发 B/C/M/RW） | kernel/interface/Semaphore*.c |
| MsgQueue | 3 | 17 | 消息队列（8 级消息优先） | kernel/interface/MsgQueue*.c |
| EventSet | 3 | 10 | 事件标志组（32 位 + 四类等待） | kernel/interface/EventSet*.c |
| Vutex | 3 | 4 | 等待变量锁（物理地址哈希，fastlock 底座） | kernel/vutex/vutex.c（**非 interface/**，03 篇 §1.1 例外） |
| Atomic | 3 | 24 | 原子操作（32/64 位各 12） | kernel/interface/KernelAtomic.c |
| Spin | 3 | 13 | 应用自旋锁 API | kernel/interface/KernelSpinlock.c |
| 合计 | — | **115**（102 + 13） | — | — |

**Spin 族归属修正**：旧版 `extract_api.py` 把 `API_Spinlock`（小写 l）写成分类前缀，导致 `API_Spin*` 被 `API_Spi` 误收为 Spi/vol6。现已改为 `API_Spin`/`API_Spipe` 最长前缀分类：Spin 13 条归 vol3，Spipe 3 条归 Pipe/vol6；本卷收全 13 条，vol6 不再重复收录。族名特例：registry 原文 `API_SpinDestory`（拼写非 Destroy）为事实库基准，本文沿用并标注。

**数量核对声明**：本卷逐条以 registry `vol=3` 过滤核对（共 115 条：SemaphoreC 13 / SemaphoreB 13 / SemaphoreM 7 / SemaphoreRW 6 / Semaphore 8 / MsgQueue 17 / EventSet 10 / Vutex 4 / Atomic 24 / Spin 13），无一遗漏、无跨卷误收。

### 0.2 同步编程模型（5 分钟）

**一个底座，五类对象（03 §2.1/§4 D1）**：SemB/C/M/RW 与 MsgQueue 共享 32768 槽的 Event 池（`config/default/kernel_cfg.h:38`，`LW_CFG_MAX_EVENTS`）；EventSet 用独立池（500，:39）；POSIX mqueue 走独立 PX 对象（见 §11.1）。对象总量预算按 Event 池算，不按"某族能建多少"算（03 §6.1）。

**对象选择矩阵（03 §6.2 代码事实版）**：

| 需求 | 选型 | 关键约束 |
|---|---|---|
| 线程互斥 + 反转治理 | SemM | 默认递归；`LW_OPTION_MUTEX_KERNEL`=WAIT_PRIORITY\|INHERIT\|DELETE_SAFE\|GLOBAL（k_option.h:220）；非 GLOBAL 会剥 DELETE_SAFE（SemaphoreMCreate.c:88~90） |
| 计数/事件通知、中断侧 post | SemC / SemB | SemB 可携带简单消息（PendEx/PostEx）；计数有上限，post 满返 ERROR_EVENT_FULL——上限即"通知语义的容量"，防丢失靠上限设计而非丢弃 |
| 读者-写者资源 | SemRW | 获取侧读者永远给写者让路；释放侧默认读者优先，`RW_PREFER_WRITER` 反转（坑 9） |
| 单/多生产者-消费者 | MsgQueue | 定槽缓冲内存有界；URGENT_0..7 分级插队 |
| 多条件状态机 | EventSet | 32 位掩码四类等待；节点在等待者 API 栈帧（坑 11） |
| 共享内存跨进程条件等待 | Vutex | 变量须落在共享物理页（物理地址为键）；是"条件等待"不是互斥（03 §4 D12） |
| 极短临界区/中断路径 | Atomic + Spin | 中断内只允许原子/自旋/Try* 与 post 族，绝不能 pend |
| 独占式"唤醒次序" | 创建选项 WAIT_PRIORITY | 谁先被释放由创建期固化，运行期不可改 |

**等待语义三态（超时参数）**：所有阻塞 API 的 ulTimeout 统一取 k_option.h:168~173：`LW_OPTION_NOT_WAIT`=0（不等待，资源不可得立即返 `ERROR_THREAD_WAIT_TIMEOUT`）、`LW_OPTION_WAIT_INFINITE`=ULONG_MAX（无限期）、或 tick 数（`LW_OPTION_WAIT_A_TICK`=1、`LW_OPTION_WAIT_A_SECOND`=CLOCKS_PER_SEC）。阻塞唤醒三条出路：①资源/事件到达（ERROR_NONE，SemM/RW 由 post 移交）；②超时（ERROR_THREAD_WAIT_TIMEOUT）；③对象被删除（ERROR_EVENT_WAS_DELETED / ERROR_EVENTSET_WAS_DELETED / ERROR_MSGQUEUE_WAS_DELETED）；创建选项带 `LW_OPTION_SIGNAL_INTER`（k_option.h:192）时信号打断返 EINTR，否则内核重算剩余超时**重新等待**（03 §3.1 流程①）。

**ISR 上下文操作面（以各实现头检代码为证）**：

| 面 | 允许 | 拒绝（函数头 `LW_CPU_GET_CUR_NESTING` 检 → ERROR_KERNEL_IN_ISR） |
|---|---|---|
| 信号量族 | post 全系、Release、Clear、Status、Flush（无 ISR 头检，纯就绪结构操作，03 §4 D9）；TryPend 显式注明"弥补 Pend 不能中断调用"（SemaphoreCPend.c:50~53 头注） | Pend（B/C/M）、PendEx、MPost、RW 全操作（PendR/PendW/Post/Delete）、Create 系、Delete、GetName、PostBPend/PostCPend |
| MsgQueue | Send/Send2/SendEx/SendEx2（满+ISR→ERROR_MSGQUEUE_FULL，MsgQueueSend.c:180~185）、TryReceive、Flush 系、Clear、Status | Create/Delete/Receive/ReceiveEx/GetName |
| EventSet | TryGet/TryGetEx、Set、Status（无头检）；Create/Delete/GetName/Get/GetEx 拒绝 | Get/GetEx 等阻塞路径（EventSetGet.c:97~101） |
| Vutex | 无（4 个全拒：vutex.c:58/:184 及文件头注） | Pend/PendEx/Post/PostEx |
| Atomic/Spin | 全族无内核锁依赖（Atomic 为 arch 原语；Spin 带 Irq/Quick 变体专配中断临界区） | 见 §9/§10 各自注意（Spin 无头检但持锁顺序/中断失配会死锁） |

**公共错误码速认（k_error.h）**：句柄无效 ERROR_KERNEL_HANDLE_NULL；对象类型错（Sem 族）ERROR_EVENT_TYPE、EventSet 族 ERROR_EVENTSET_TYPE、队列族 ERROR_MSGQUEUE_TYPE；超时 ERROR_THREAD_WAIT_TIMEOUT（1503 区）；对象已删 ERROR_EVENT_WAS_DELETED(1505)/ERROR_EVENTSET_WAS_DELETED(2004)/ERROR_MSGQUEUE_WAS_DELETED(2505)；信号量满 ERROR_EVENT_FULL、非 owner 释放 ERROR_EVENT_NOT_OWN(1506)、计数越界释放 ERROR_EVENT_NULL；队列满 ERROR_MSGQUEUE_FULL、超长 ERROR_MSGQUEUE_MSG_LEN、空缓冲 ERROR_MSGQUEUE_MSG_NULL、选项错 ERROR_MSGQUEUE_OPTION(2508)；EventSet 等待方式错 ERROR_EVENTSET_WAIT_TYPE、设置选项错 ERROR_EVENTSET_OPTION；名空 ERROR_KERNEL_PNAME_NULL、名过长 ERROR_KERNEL_PNAME_TOO_LONG。POSIX 风格错误（EINTR/EDEADLK/E2BIG/EINVAL/EBUSY/EFAULT）原样返回。Create 系成功把句柄同时写回 `*pulId` 并作为返回值；失败返回 `LW_OBJECT_HANDLE_INVALID`（错误码经 _ErrorHandle 记 errno/调试日志，POSIX 包装层可读 errno）。

**通用纪律（详版见 03 §6.4 坑 1~13，本文各条目已落到注意项）**：阻塞调用禁止在 ISR/调度器锁定路径使用；删除 API 均取 `LW_OBJECT_HANDLE *`（原地清 0 句柄）而非值；等待队列排序（FIFO/PRIORITY）创建时固化；容器隔离默认生效，跨容器共享挂 `LW_OPTION_OBJECT_SRTP_SHARED`（k_option.h:56，03 §6.2），驱动/内核模块必须 `LW_OPTION_OBJECT_GLOBAL`（k_option.h:43~59 头注，SRTPE 构建下 GLOBAL=0 被禁）。

---

## 1. 计数信号量族 SemaphoreC（13 条）

**族定位**：可计数的资源信号量/事件通知（03 §2.4 字段映射：`ulCounter` 计数值、`ulMaxCounter` 上限；Q0 单等待队列）。互斥语义请用 SemM（本族无反转治理）。

**族级示例（语义级 C，未编译）**——生产者-消费者（ISR 侧 post 通知场景）：

```c
#include <SylixOS.h>
#define SLOT_NUM   8
static LW_OBJECT_HANDLE  hFree, hFull;      /* hFree:空闲槽计数; hFull:占用槽计数 */

static VOID  consumer (VOID *arg) {         /* 消费者任务 */
    for (;;) {
        API_SemaphoreCPend(hFull, LW_OPTION_WAIT_INFINITE);   /* 等产品   */
        /* 取走一个产品（任务上下文，可阻塞） */
        API_SemaphoreCPost(hFree);                              /* 归还槽位 */
    }
}

static VOID  isr_producer (VOID) {          /* 中断中投递"事件到来了"通知（语义级示意） */
    API_SemaphoreCPost(hFull);              /* post 系 ISR 合法；满则返 ERROR_EVENT_FULL */
}

VOID  sync_init (VOID) {
    /* 中断处理器如需同步建对象，须在初始化任务/驱动入口先建好 */
    API_SemaphoreCCreate("free", SLOT_NUM, SLOT_NUM, LW_OPTION_WAIT_FIFO, &hFree);
    API_SemaphoreCCreate("full", 0,        SLOT_NUM, LW_OPTION_WAIT_FIFO, &hFull);
}
```

---

#### API_SemaphoreCCreateEx — 建立计数信号量（扩展，带私有数据）｜SemaphoreCCreate.c:50
原型：`LW_OBJECT_HANDLE API_SemaphoreCCreateEx(CPCHAR pcName, ULONG ulInitCounter, ULONG ulMaxCounter, ULONG ulOption, PVOID pvPrivDataPtr, LW_OBJECT_ID *pulId)`
- 参数：ulMaxCounter 计数值上限（post 超限返 ERROR_EVENT_FULL）；pvPrivDataPtr 私有数据挂 `EVENT_pvPtr`（Get/Set 族读写；POSIX 命名信号量用它挂 pxsem，posix/semaphore/semaphore.c:336~387）。
- 返回：句柄；失败 `LW_OBJECT_HANDLE_INVALID`（ISR 调用→ERROR_KERNEL_IN_ISR、名过长、Event 池满 ERROR_EVENT_FULL 等经 errno）。ISR：拒绝。
- 注意：`API_SemaphoreCCreate`（同文件 :160）= 本函数 pvPrivDataPtr=LW_NULL 的包装。等待序/打断选项创建期固化；跨容器共享加 LW_OPTION_OBJECT_SRTP_SHARED。

#### API_SemaphoreCCreate — 建立计数信号量｜SemaphoreCCreate.c:160
原型：`LW_OBJECT_HANDLE API_SemaphoreCCreate(CPCHAR pcName, ULONG ulInitCounter, ULONG ulMaxCounter, ULONG ulOption, LW_OBJECT_ID *pulId)`
- 等价 CCreateEx(…, LW_NULL, pulId)（SemaphoreCCreate.c:167），无私有数据槽。其余同 CCreateEx；ISR：拒绝（包装自 Ex，头检在 Ex 内）。

#### API_SemaphoreCDelete — 删除计数信号量｜SemaphoreCDelete.c:43
原型：`ULONG API_SemaphoreCDelete(LW_OBJECT_HANDLE *pulId)`
- 语义：先关句柄并置 ucType=UNUSED，再把等待者全踢醒（每个置 `TCB_ucIsEventDelete=DELETE`、ACT_OTHER 入就绪，:101~117）——等待者醒来分诊得 ERROR_EVENT_WAS_DELETED（03 §3.2）；对象还池。ISR：拒绝。
- 注意：`*pulId` 调用后被清；对共享对象（SRTP_SHARED）删除受容器校验约束。比逐个 post 清场更省（一次关中断线性踢）。

#### API_SemaphoreCPost — 释放计数信号量｜SemaphoreCPost.c:41
原型：`ULONG API_SemaphoreCPost(LW_OBJECT_HANDLE ulId)`
- 语义：有等待者则按 FIFO 取最老/按 PRIORITY 取当前最高者单播唤醒（唤醒一律 `LW_SCHED_ACT_INTERRUPT` 入就绪环，:95~98，03 §3.2）；无等待者则计数++，已满返 `ERROR_EVENT_FULL`（:112~115，**不是静默丢弃**，坑 5）。
- ISR：允许（无 ISR 头检）。注意：中断高频通知用上限=1 的信号量会丢通知——换 MsgQueue 或按上限设计。

#### API_SemaphoreCPend — 等待计数信号量｜SemaphoreCPend.c:70
原型：`ULONG API_SemaphoreCPend(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 语义：计数>0 则 `--` 即返；否则按创建选项入 FIFO/优先级桶队列（登记 `TCB_ppringPriorityQueue`，阻塞期间不得改优先级——坑 7），超时/唤醒/删除三选一（03 §3.1 流程①）；SIGNAL_INTER 选项下信号打断返 EINTR，否则重算超时重等（:171~183）。
- 返回：ERROR_NONE / ERROR_THREAD_WAIT_TIMEOUT / ERROR_EVENT_WAS_DELETED / EINTR。ISR：**拒绝**（:87~91 头检）。
- 注意：ulTimeout=NOT_WAIT 时**仍不同于 TryPend**——TryPend 允许 ISR（文件头注 :50~53，坑 6）。

#### API_SemaphoreCTryPend — 无阻塞等待计数信号量｜SemaphoreCTryPend.c:42
原型：`ULONG API_SemaphoreCTryPend(LW_OBJECT_HANDLE ulId)`
- 语义：等价 NOT_WAIT 的 pend（计数>0 即取走）；取不到返 ERROR_THREAD_WAIT_TIMEOUT。ISR：允许（头注明示为弥补 Pend 不能进中断，SemaphoreCPend.c:52）。

#### API_SemaphoreCRelease — 批量释放计数信号量｜SemaphoreCRelease.c:42
原型：`ULONG API_SemaphoreCRelease(LW_OBJECT_HANDLE ulId, ULONG ulReleaseCounter, ULONG *pulPreviousCounter)`
- 语义：循环 Release 个计数（有等待者则逐个唤醒，无则计数++）；释放前把原计数写回 `*pulPreviousCounter`（可 NULL）。ulReleaseCounter=0 返 ERROR_EVENT_NULL；中途到上限返 ERROR_EVENT_FULL（:125~126，此前已释放部分生效）。ISR：允许。

#### API_SemaphoreCClear — 清空计数信号量｜SemaphoreCClear.c:39
原型：`ULONG API_SemaphoreCClear(LW_OBJECT_HANDLE ulId)`
- 语义：计数清 0（不碰等待队列；等待者继续等）。ISR：允许。注意：清空与"删除"不同，不唤醒任何线程。

#### API_SemaphoreCFlush — 唤醒全部等待者｜SemaphoreCFlush.c:41
原型：`ULONG API_SemaphoreCFlush(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- 语义：把 Q0 全部等待者按成功路径唤醒（非删除语义），`*pulThreadUnblockNum` 输出被解锁数（可 NULL）。ISR：允许（无头检）；唤醒量大时关中断时长线性，注意预算（03 §5）。

#### API_SemaphoreCStatus — 查询状态｜SemaphoreCStatus.c:43
原型：`ULONG API_SemaphoreCStatus(LW_OBJECT_HANDLE ulId, ULONG *pulCounter, ULONG *pulOption, ULONG *pulThreadBlockNum)`
- 输出：当前计数值/创建选项/等待线程数（Q0 `WQ_usNum`），均可 NULL。ISR：允许。返回 ERROR_NONE 或句柄/类型错。

#### API_SemaphoreCStatusEx — 查询状态（扩展）｜SemaphoreCStatusEx.c:42
原型：`ULONG API_SemaphoreCStatusEx(LW_OBJECT_HANDLE ulId, ULONG *pulCounter, ULONG *pulOption, ULONG *pulThreadBlockNum, ULONG *pulMaxCounter)`
- 在 Status 基础上多输出上限 ulMaxCounter。调试排"为何 post 返 FULL"用此查上限现场。ISR：允许。

#### API_SemaphoreCPrivDataGet — 取私有数据指针｜SemaphoreCPrivData.c:38
原型：`ULONG API_SemaphoreCPrivDataGet(LW_OBJECT_HANDLE ulId, PVOID *ppvPrivDataPtr)`
- 语义：把 CreateEx 存入的 `EVENT_pvPtr` 读出（:87）。ppvPrivDataPtr=NULL 返 ERROR_KERNEL_PNAME_NULL。ISR：允许。注意：只有 SemC 族提供数据槽 API（POSIX 信号量注册表依赖，posix/semaphore/semaphore.c:387）。

#### API_SemaphoreCPrivDataSet — 设私有数据指针｜SemaphoreCPrivData.c:104
原型：`ULONG API_SemaphoreCPrivDataSet(LW_OBJECT_HANDLE ulId, PVOID pvPrivDataPtr)`
- 覆盖写 `EVENT_pvPtr`（需自行管理生命周期与并发）。ISR：允许。

---

## 2. 二值信号量族 SemaphoreB（13 条）

**族定位**：0/1 二值量 + "简单消息"指针投递（PostEx 带 pvMsgPtr，PendEx 收 `*ppvMsgPtr`，经 `TCB_pvMsgBoxMessage` 直投，SemaphoreBPostEx.c:87~108、SemaphoreBPendEx.c:133/:197，03 §2.1 字段表）。经典用途：任务与 ISR 的哑通知、持锁协议步进。

**族级示例（语义级）**——"ISR 干活、任务收尾" + 简单消息携带数据指针：

```c
#include <SylixOS.h>
static LW_OBJECT_HANDLE  hEvt;
static VOID  waiter_task (VOID *arg) {
    VOID *pMsg;
    for (;;) {
        API_SemaphoreBPendEx(hEvt, LW_OPTION_WAIT_INFINITE, &pMsg);  /* 阻塞等待 */
        if (pMsg) { /* PostEx 带来的"简单消息"（指针，生命周期由发送方保证） */ }
    }
}
static VOID  some_isr (VOID *arg) {
    API_SemaphoreBPostEx(hEvt, arg);   /* ISR 允许；携带一个指针通知任务 */
}
```
注意：二值量已置位时再 post 返 ERROR_EVENT_FULL（通知不合并、不排队）——需要排队语义换 MsgQueue；"先取后置"的空窗用 `API_SemaphorePostBPend` 原子对（§5）。

---

#### API_SemaphoreBCreate — 建立二值信号量｜SemaphoreBCreate.c:49
原型：`LW_OBJECT_HANDLE API_SemaphoreBCreate(CPCHAR pcName, BOOL bInitValue, ULONG ulOption, LW_OBJECT_ID *pulId)`
- bInitValue=LW_TRUE 初始即置位；ulOption 创建选项。返回：句柄/`LW_OBJECT_HANDLE_INVALID`。ISR：拒绝。注意：名字可 LW_NULL（匿名，靠句柄使用）。

#### API_SemaphoreBDelete — 删除二值信号量｜SemaphoreBDelete.c:44
原型：`ULONG API_SemaphoreBDelete(LW_OBJECT_HANDLE *pulId)`
- 同 CDelete 语义（踢等待者给 ERROR_EVENT_WAS_DELETED）。ISR：拒绝。`*pulId` 原地清 0。

#### API_SemaphoreBPend — 等待二值信号量｜SemaphoreBPend.c:70
原型：`ULONG API_SemaphoreBPend(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 计数=1 则取走（置 0）返回；0 则阻塞（PRIORITY/FIFO 由创建选项定）。返回/ISR/信号打断语义同 CPend（SemaphoreBPend.c 头注 :56 区注明 TryPend 可进中断而本 API 不可）。

#### API_SemaphoreBPendEx — 等待二值信号量并收简单消息｜SemaphoreBPendEx.c:72
原型：`ULONG API_SemaphoreBPendEx(LW_OBJECT_HANDLE ulId, ULONG ulTimeout, PVOID *ppvMsgPtr)`
- 成功唤醒后 `*ppvMsgPtr` 输出消息指针（无消息则为 NULL；:133 取 `EVENT_pvPtr`、:197 取直投的 `TCB_pvMsgBoxMessage`）。ppvMsgPtr 可 NULL（纯等）。ISR：拒绝。

#### API_SemaphoreBPost — 释放二值信号量｜SemaphoreBPost.c:41
原型：`ULONG API_SemaphoreBPost(LW_OBJECT_HANDLE ulId)`
- 有等待者唤醒一个（单播）；无等待者且计数=0 则置 1；**已置位再 post 返 ERROR_EVENT_FULL**（:199~209 同构于 BPost2 无等待分支）。ISR：允许。

#### API_SemaphoreBPost2 — 释放并报告被激活者｜SemaphoreBPost.c:128
原型：`ULONG API_SemaphoreBPost2(LW_OBJECT_HANDLE ulId, LW_OBJECT_HANDLE *pulId)`
- 唤醒路径把被激活线程句柄写 `*pulId`（:189~191）；无等待者则 `*pulId=LW_OBJECT_HANDLE_INVALID`（:139~141）且计数置 1/返 FULL。ISR：允许（__KERNEL_EXIT 切换推迟到退出路径）。

#### API_SemaphoreBPostEx — 释放并携带简单消息｜SemaphoreBPostEx.c:42
原型：`ULONG API_SemaphoreBPostEx(LW_OBJECT_HANDLE ulId, PVOID pvMsgPtr)`
- 有等待者：消息经低层直投等待者 `TCB_pvMsgBoxMessage`（:87/:91）；无等待者且计数=0：置位并把 pvMsgPtr 存 `EVENT_pvPtr`（:108，后续 PendEx 取）；计数=1：返 ERROR_EVENT_FULL。ISR：允许。

#### API_SemaphoreBPostEx2 — 携带简单消息并报告被激活者｜SemaphoreBPostEx.c:131
原型：`ULONG API_SemaphoreBPostEx2(LW_OBJECT_HANDLE ulId, PVOID pvMsgPtr, LW_OBJECT_HANDLE *pulId)`
- = BPostEx 语义 + BPost2 的 `*pulId` 报告（无等待者输出 LW_OBJECT_HANDLE_INVALID）。ISR：允许。

#### API_SemaphoreBRelease — 批量释放｜SemaphoreBRelease.c:42
原型：`ULONG API_SemaphoreBRelease(LW_OBJECT_HANDLE ulId, ULONG ulReleaseCounter, BOOL *pbPreviousValue)`
- 循环释放（有等待者逐个唤醒）；`*pbPreviousValue` 记录释放前状态；ulReleaseCounter=0 返 ERROR_EVENT_NULL；二值量只能到 1，多余释放返 ERROR_EVENT_FULL（:122~123）。ISR：允许。

#### API_SemaphoreBClear — 清位（计数清 0）｜SemaphoreBClear.c:40
原型：`ULONG API_SemaphoreBClear(LW_OBJECT_HANDLE ulId)`
- 置 0 不唤醒。ISR：允许。

#### API_SemaphoreBFlush — 唤醒全部等待者｜SemaphoreBFlush.c:42
原型：`ULONG API_SemaphoreBFlush(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- 成功路径全踢（非删除标记），输出解锁数。ISR：允许（线性关中断预算见 03 §5）。

#### API_SemaphoreBStatus — 查询状态｜SemaphoreBStatus.c:42
原型：`ULONG API_SemaphoreBStatus(LW_OBJECT_HANDLE ulId, BOOL *pbValue, ULONG *pulOption, ULONG *pulThreadBlockNum)`
- 输出：当前 0/1、创建选项、等待者数，均可 NULL。ISR：允许。

#### API_SemaphoreBTryPend — 无阻塞等待｜SemaphoreBTryPend.c:42
原型：`ULONG API_SemaphoreBTryPend(LW_OBJECT_HANDLE ulId)`
- 计数=1 取走返 ERROR_NONE；否则 ERROR_THREAD_WAIT_TIMEOUT。ISR：允许（文件头注明弥补 Pend 限制，SemaphoreBTryPend.c 头注）。

---

## 3. 互斥信号量族 SemaphoreM（7 条）

**族定位**：互斥体。字段映射（03 §2.4）：`ulCounter`=0/1、`pvTcbOwn`=owner、`ulMaxCounter`=**owner 原优先级凭据**、`pvPtr`=递归层数、`ucCeilingPriority`=天花板。治理算法由选项二选一：`LW_OPTION_INHERIT_PRIORITY`（PIP）或默认 0 值 `LW_OPTION_PRIORITY_CEILING`（PCP）（k_option.h:199~200，**不置 INHERIT 即天花板**，D6）。**PCP 与 PIP 的抬升都是"懒执行"**：只在竞争者 pend 失败瞬间发生（SemaphoreMPend.c:172 区 `_EventPrioTryBoost`），无竞争时 owner 不升（03 §8 不确定点 6）。

**族级示例（语义级）——PIP + 递归错误处理 + owner 检查**：

```c
#include <SylixOS.h>
static LW_OBJECT_HANDLE  hLock;

static VOID  low_task (VOID *arg) {                     /* 低优先级 owner */
    API_SemaphoreMPend(hLock, LW_OPTION_WAIT_INFINITE); /* 获锁；此后若高优任务
                                                           来抢，PIP 会把我抬到其优先级
                                                           （INHERIT 选项）直到释放 */
    API_TimeSleep(LW_OPTION_WAIT_A_TICK);               /* 长时间临界区 */
    API_SemaphoreMPost(hLock);                          /* 释放=还原优先级凭据 */
}

static VOID  high_task (VOID *arg) {
    ULONG ulErr;
    ulErr = API_SemaphoreMPend(hLock, 100);             /* 竞争被阻塞 */
    if (ulErr == ERROR_THREAD_WAIT_TIMEOUT) { /* 等 100 tick 超时 */ }
    ulErr = API_SemaphoreMPend(hLock, 10);              /* 自递归 + ERRORCHECK 选项下 */
    if (ulErr == EDEADLK)      { /* 重入被拒绝（LW_OPTION_ERRORCHECK） */ }
    else if (ulErr == ERROR_NONE) {
        API_SemaphoreMPost(hLock);                      /* 每层 pend 配一次 post */
    }
    API_SemaphoreMPost(hLock);
}

VOID  mutex_init (VOID) {
    /* 推荐组合 LW_OPTION_MUTEX_KERNEL；ucCeilingPriority 用默认天花板即可 */
    if (API_SemaphoreMCreate("reg", LW_PRIO_DEF_CEILING,
                             LW_OPTION_MUTEX_KERNEL, &hLock)
                             == LW_OBJECT_HANDLE_INVALID) { /* 建锁失败处理 */ }
}
```

**族共性注意（逐条落到 API）**：
- 递归默认放行（`LW_OPTION_RECURSIVE`=0，递归层数在 `EVENT_pvPtr`，MPend.c:160）；`LW_OPTION_NORMAL` 跳过 owner 检查——owner 二次 pend 会自锁到超时（坑 1，不推荐）；`LW_OPTION_ERRORCHECK` 递归返 EDEADLK（MPend.c:152~164）。
- MPost 的 owner 校验：非 owner 释放返 `ERROR_EVENT_NOT_OWN`（MPost.c:109~113）；post 是"还+交"一条路径：还原旧 owner 优先级→现场登记新 owner 凭据→直接唤醒（03 §3.3/§4 D7）。
- DELETE_SAFE：获锁与移交时 `LW_THREAD_SAFE_INKERN`，旧 owner 在自身 MPost 内核出口后 `LW_THREAD_UNSAFE`（MPost.c:153~155）——安全模式使持锁者不可被删/停（D8）；**非 GLOBAL 创建的互斥 DELETE_SAFE 位被静默剥除**（MCreate.c:88~90，坑 3）。
- MDelete 取句柄指针（`*pulId`）；删除时等待者全踢 + owner 优先级还原（MDelete.c:129~141）；owner 已死（TCB 表无）跳过还原（:138~140）。
- 天花板参数无论 PIP/PCP 都被校验并存储（MCreate.c:75~79/:117）——选 PIP 时非法天花板值仍会导致创建失败（坑 4）。
- owner 死亡自动解锁只覆盖"容器构建 + `LW_OPTION_SRTPE_MUTEX`"对象（MOwnerRelease 全池回收）；内核互斥（MUTEX_KERNEL）无自动回收（01-总体 §10.3、03 §8 不确定点 3）。

---

#### API_SemaphoreMCreate — 建立互斥信号量｜SemaphoreMCreate.c:57
原型：`LW_OBJECT_HANDLE API_SemaphoreMCreate(CPCHAR pcName, UINT8 ucCeilingPriority, ULONG ulOption, LW_OBJECT_ID *pulId)`
- 参数：ucCeilingPriority 天花板优先级（PCP 用；PIP 下无效但仍校验）；ulOption 建议 `LW_OPTION_MUTEX_KERNEL` 或自组（WAIT_PRIORITY/WAIT_FIFO、INHERIT/默认 CEILING、ERRORCHECK/NORMAL、DELETE_SAFE、OBJECT_GLOBAL；用户态 POSIX 互斥加 LW_OPTION_SRTPE_MUTEX，:123~126）。
- 返回：句柄/`LW_OBJECT_HANDLE_INVALID`（优先级非法 ERROR_THREAD_PRIORITY_WRONG、名过长、池满 ERROR_EVENT_FULL）。ISR：拒绝。
- 注意：初始未持有（counter=LW_TRUE）；`ulMaxCounter` 被初始化为 `LW_PRIO_LOWEST` 作 owner 优先级凭据槽（:116）；非 GLOBAL 剥 DELETE_SAFE（:88~90）。

#### API_SemaphoreMPend — 等待互斥信号量｜SemaphoreMPend.c:80
原型：`ULONG API_SemaphoreMPend(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 空闲：置 0、记 owner 与其优先级凭据（:141~150），DELETE_SAFE 下进安全模式；owner 重入：ERRORCHECK→EDEADLK，NORMAL 跳过检查，否则递归层数++（:152~164）；他人持有：`_EventPrioTryBoost` 抬升 owner（PIP=抬到本线程优先级/PCP=抬到天花板，_EventHighLevel.c:195~213）后自己阻塞。
- 返回：ERROR_NONE/ERROR_THREAD_WAIT_TIMEOUT/EDEADLK/EINTR。ISR：**拒绝**（:87~91 区）。

#### API_SemaphoreMPost — 释放互斥信号量｜SemaphoreMPost.c:53
原型：`ULONG API_SemaphoreMPost(LW_OBJECT_HANDLE ulId)`
- owner 校验（:109~113，非 owner 返 ERROR_EVENT_NOT_OWN）；递归层数先递减（:115~119）；有等待者走移交路径：还原旧 owner（`_EventPrioTryResume`，:135）→ 新 owner 凭据登记（其当前优先级，:137~138）→ 直接激活；无等待者：置空闲并清凭据（:158~172）。ISR：**拒绝**。
- 注意：移交路径**不立即**把新 owner 抬到天花板（懒治理，03 §8 不确定点 6）；漏 MPost（异常早退）使线程滞留安全模式永不可删（坑 8）；死 owner 悬挂的互斥请用 MDelete 清场。

#### API_SemaphoreMDelete — 删除互斥信号量｜SemaphoreMDelete.c:51
原型：`ULONG API_SemaphoreMDelete(LW_OBJECT_HANDLE *pulId)`
- 语义：关句柄置 UNUSED → 全踢等待者（DELETE 标记，ACT_OTHER）→ owner 若存活按 `EVENT_ulMaxCounter` 凭据还原优先级（:129~141）→ 还池；DELETE_SAFE 且 owner 存活则在出口补 `LW_THREAD_UNSAFE_EX`（:154~158）。ISR：拒绝。`*pulId` 原地清 0。
- 注意：本 API 是死锁悬挂互斥的清理手段（坑 2）；删除期间 owner 的 SAFE 配对由本函数代清，勿重复调用 UNSAFE。

#### API_SemaphoreMOwnerRelease — 释放某线程持有的全部 SRTPE 互斥｜SemaphoreMDelete.c:176
原型：`ULONG API_SemaphoreMOwnerRelease(PLW_CLASS_TCB ptcbCur)`
- 语义：**容器回收专用**（LW_CFG_CONTAINER_EN 下编译，:174）：全池扫描 `LW_CFG_MAX_EVENTS`(32768) 个 Event，凡 `ulConExOption` 带 SRTPE_MUTEX 且 owner==ptcbCur 者逐一构建句柄调 MDelete（:183~193）。线程删除/重启钩子调用点见 _ThreadMiscLib.c:390/:422（03 §1.2）。
- ISR：拒绝。注意：应用**不要直接调用**（参数是内核 TCB 指针）；普通内核互斥不在回收范围——内核模块线程死亡要自管锁生命周期。

#### API_SemaphoreMStatus — 查询互斥状态｜SemaphoreMStatus.c:44
原型：`ULONG API_SemaphoreMStatus(LW_OBJECT_HANDLE ulId, BOOL *pbValue, ULONG *pulOption, ULONG *pulThreadBlockNum)`
- 输出：是否空闲、创建选项、等待者数。ISR：允许（只读现场）。

#### API_SemaphoreMStatusEx — 查询互斥状态（扩展）｜SemaphoreMStatusEx.c:44
原型：`ULONG API_SemaphoreMStatusEx(LW_OBJECT_HANDLE ulId, BOOL *pbValue, ULONG *pulOption, ULONG *pulThreadBlockNum, LW_OBJECT_HANDLE *pulOwnerId)`
- 多输出 owner 句柄（空闲时无效）。调试"谁持锁/非 owner post"用此。ISR：允许。

---

## 4. 读写信号量族 SemaphoreRW（6 条）

**族定位**：读者-写者。双队列 Q0=读、Q1=写（03 §2.1）；读释放可**批量唤醒全部等待读**（SemaphoreRWPost.c:167~192，多播，D5）；获取侧读者永远给写者让路（RWPend.c:112~113），释放侧默认读者优先（`RW_PREFER_READER`=0，k_option.h:229），`LW_OPTION_RW_PREFER_WRITER`（:230）反转——两向偏好不对称是设计事实（坑 9）。读锁不支持"释放一个读"计数外的复杂递归（读者可重入计数在 ulCounter，写者递归计数在 pvPtr）。

**族级示例（语义级）——多读单写缓存**：

```c
#include <SylixOS.h>
static LW_OBJECT_HANDLE  hRw;
static volatile INT      g_shared;

static VOID  reader (VOID *arg) {
    INT  v;
    API_SemaphoreRWPendR(hRw, LW_OPTION_WAIT_INFINITE);   /* 读锁（可并发） */
    v = g_shared;                                          /* 读临界区 */
    API_SemaphoreRWPost(hRw);
    /* 注意：post 无"读/写"之分——内核按持有态判别释放单位 */
}
static VOID  writer (VOID *arg) {
    API_SemaphoreRWPendW(hRw, LW_OPTION_WAIT_INFINITE);   /* 写锁（独占） */
    g_shared = 1;
    API_SemaphoreRWPost(hRw);
}
```
注意：创建时 `ulOption` 含 RW_PREFER_WRITER 才写者优先（释放侧）；读写锁 API **全部禁止 ISR**（头检，与信号量 post 族不同——RW 释放可能多播唤醒，03 §4 D9 口径只对 Sem 族 post）。

---

#### API_SemaphoreRWCreate — 建立读写信号量｜SemaphoreRWCreate.c:42
原型：`LW_OBJECT_HANDLE API_SemaphoreRWCreate(CPCHAR pcName, ULONG ulOption, LW_OBJECT_ID *pulId)`
- ulOption：等待序 + DELETE_SAFE（写者持锁期间安全模式）+ `LW_OPTION_RW_PREFER_WRITER` + ERRORCHECK/RECURSIVE（写递归语义，k_option.h:206~208 注明适用于 RW）+ NORMAL。返回：句柄/INVALID。ISR：拒绝。

#### API_SemaphoreRWDelete — 删除读写信号量｜SemaphoreRWDelete.c:37
原型：`ULONG API_SemaphoreRWDelete(LW_OBJECT_HANDLE *pulId)`
- 双队列（读/写等待者）全踢（DELETE 标记）+ owner（写者）凭据/安全处理，同 MDelete 模式。ISR：拒绝（文件头注"RW 所有操作均不能在中断中运行"）。

#### API_SemaphoreRWPendR — 获取读锁｜SemaphoreRWPend.c:51
原型：`ULONG API_SemaphoreRWPendR(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 无写者/无等待写者时读者数++ 即返；有等待写者则读者让路阻塞（RWPend.c:112~113）。返回：ERROR_NONE/超时/删除/EDEADLK（ERRORCHECK 重入读?——错误码集见 :51 区）。ISR：**拒绝**。

#### API_SemaphoreRWPendW — 获取写锁｜SemaphoreRWPend.c:201
原型：`ULONG API_SemaphoreRWPendW(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 无读者且无写者时获写锁（owner=本线程）；否则阻塞进 Q1。写者递归默认放行/ERRORCHECK 报 EDEADLK/NORMAL 不查（同 SemM 选项语义，k_option.h:206~208）。ISR：**拒绝**。

#### API_SemaphoreRWPost — 释放读/写锁｜SemaphoreRWPost.c:35
原型：`ULONG API_SemaphoreRWPost(LW_OBJECT_HANDLE ulId)`
- 按持有态判别：读持有则读者数--，最后一个读者释放时若有人在等读且无写者/写者等待被偏好抑制，则**批量唤醒全部等待读**（RWPost.c:167~192，多播）；写持有则还原 owner 优先级凭据并把锁移交下一个等待写者（有）或开放读（无）。非持有者 post 返 ERROR_EVENT_NOT_OWN。ISR：**拒绝**（RWPost.c 头注"不可在中断中操作"）。

#### API_SemaphoreRWStatus — 查询读写锁状态｜SemaphoreRWStatus.c:40
原型：`ULONG API_SemaphoreRWStatus(LW_OBJECT_HANDLE ulId, ULONG *pulRWCount, ULONG *pulRPend, ULONG *pulWPend, ULONG *pulOption, LW_OBJECT_HANDLE *pulOwnerId)`
- 输出：并发读写操作数、阻塞读/写等待数、选项、写 owner 句柄，均可 NULL。ISR：允许。

---

## 5. 通用信号量族 Semaphore（8 条）

**族定位**：按句柄类号 switch 转发的薄分发层（03 §6.4 坑 13）。覆盖矩阵（源码核实）：Pend→B/C/M；Post→B/C/M/RW；Delete→B/C/M/RW；Flush→**仅 B/C**；GetName→B/C/M/RW（按 `EVENT_ucType` switch，SemaphoreGetName.c:73~97）；Show→B/C/M/RW。句柄类错统一得 ERROR_KERNEL_HANDLE_NULL（_ObjectClassOK 失配），**不会**给"类型错"提示。

**族级示例（语义级）——按句柄无差别操作**：

```c
#include <SylixOS.h>
/* 把"信号量式对象"的清理写成一个函数（B/C/M/RW 通吃，句柄存活时用） */
static VOID  release_any_sem (LW_OBJECT_HANDLE hSem) {
    ULONG ulErr = API_SemaphorePost(hSem);        /* B/C/M/RW 均可 */
    if (ulErr == ERROR_EVENT_FULL)      { /* 已满：通知语义丢一次，勿重试 */ }
    else if (ulErr == ERROR_EVENT_NOT_OWN) { /* 互斥/写锁被别人持有 */ }
}
```

---

#### API_SemaphorePend — 等待信号量（通用）｜SemaphorePend.c:51
原型：`ULONG API_SemaphorePend(LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- switch 类号 → BPend/CPend/MPend（SemaphorePend.c:59~75）。ISR：拒绝（B/C/M pend 均拒）。注意：RW 不接受（SemRW 没有"通用等"语义）；句柄错返 ERROR_KERNEL_HANDLE_NULL。

#### API_SemaphorePost — 释放信号量（通用）｜SemaphorePost.c:35
原型：`ULONG API_SemaphorePost(LW_OBJECT_HANDLE ulId)`
- → BPost/CPost/MPost/RWPost（SemaphorePost.c:43~65）。ISR：**随目标族**——B/C 允许、M/RW 拒（错误码 ERROR_KERNEL_IN_ISR）；不要在 ISR 里用它 post 互斥。

#### API_SemaphoreDelete — 删除信号量（通用）｜SemaphoreDelete.c:37
原型：`ULONG API_SemaphoreDelete(LW_OBJECT_HANDLE *pulId)`
- → B/C/M/RWDelete（SemaphoreDelete.c:45~67）。ISR：拒绝。POSIX 信号量回收即走此（posix/semaphore/semaphore.c:416/:648）。

#### API_SemaphoreFlush — 唤醒全部等待者（通用）｜SemaphoreFlush.c:36
原型：`ULONG API_SemaphoreFlush(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- **仅 B/C**（SemaphoreFlush.c:44~54）；对 M/RW 句柄返 ERROR_KERNEL_HANDLE_NULL。ISR：允许（B/C Flush 允许）。

#### API_SemaphorePostBPend — 释放后原子等待（B 语义）｜SemaphorePostPend.c:44
原型：`ULONG API_SemaphorePostBPend(LW_OBJECT_HANDLE ulIdPost, LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 头注：先释放 ulIdPost（B/C/M 均可，:75~81 校验）**中间无任务切换**再等 ulId（**二值**）；ulIdPost 释放失败立即返其错误（:92~96）。用于握手类协议步进（先 signal 再 wait 的原子对，03 §6.4 坑 13）。ISR：拒绝（:64~68）。

#### API_SemaphorePostCPend — 释放后原子等待（C 语义）｜SemaphorePostPend.c:225
原型：`ULONG API_SemaphorePostCPend(LW_OBJECT_HANDLE ulIdPost, LW_OBJECT_HANDLE ulId, ULONG ulTimeout)`
- 同上，等待目标为**计数**信号量（ulId 类号校验 _OBJECT_SEM_C）。ISR：拒绝。

#### API_SemaphoreGetName — 取信号量名｜SemaphoreGetName.c:42
原型：`ULONG API_SemaphoreGetName(LW_OBJECT_HANDLE ulId, PCHAR pcName)`
- B/C/M/RW 通用；pcName 缓冲需 ≥ `LW_CFG_OBJECT_NAME_SIZE`（32）+1。pcName=NULL 返 ERROR_KERNEL_PNAME_NULL。ISR：拒绝（:50）。

#### API_SemaphoreShow — 打印信号量信息｜kernel/show/SemaphoreShow.c:45（registry vol3）
原型：`ULONG API_SemaphoreShow(LW_OBJECT_HANDLE ulId, ...)`
- 调试打印：按类分派 Status 族 + owner/等待者名（show/SemaphoreShow.c:81~120 分派、:146~200 打印 owner 与等待队列画像）。ISR：不宜（内部调 GetName/Status 且打印）。Show 家族属调试面，行为随内核日志配置变化。

---

## 6. 消息队列族 MsgQueue（17 条）

**族定位**：定槽缓冲消息队列（Event 套壳 + MSGQUEUE 子块，03 §2.3/§3.4）。8 条消息优先级链 + `uiMap` 位图（`archFindLsb` 取最高优先消息级，_MsgQueueLib.c:72~97）；等待队列 Q0=收、Q1=发。容量开销：`容量×(节点头+ROUND_UP(最大消息长,size_t))` 一次性内核堆分配（MsgQueueCreate.c:117~131）。发送可选直投：接收者已在等时**绕过队列槽一次拷贝直写其登记缓冲**（MsgQueueSend.c:127~169，D7 同构）；发送者因满阻塞**不预登记消息**，被唤醒走 `__re_send` 完整重试（:230~242）。

**族级示例（语义级）——优先级消息（告警插队）**：

```c
#include <SylixOS.h>
#define MAX_MSG   32
#define MSG_LEN   128
static LW_OBJECT_HANDLE  hQ;

static VOID  monitor_task (VOID *arg) {          /* 消费端 */
    UINT8  buf[MSG_LEN];
    size_t len;
    for (;;) {
        ULONG ulErr = API_MsgQueueReceive(hQ, buf, sizeof(buf), &len,
                                          LW_OPTION_WAIT_INFINITE);
        if (ulErr == ERROR_NONE)   { /* len 字节消息（默认 NOERROR 截断语义） */ }
        else if (ulErr == E2BIG)   { /* ReceiveEx 显式去掉 NOERROR 时：缓冲太小 */ }
    }
}
static VOID  event_src (VOID *arg) {             /* 事件源 */
    UINT8  m[MSG_LEN];
    /* 普通日志消息：FIFO 尾插 */
    API_MsgQueueSendEx(hQ, m, 64, LW_OPTION_URGENT_7);   /* 优先级 7（最低） */
    /* 告警消息：URGENT_0 最高优先，先于普通消息被取走 */
    API_MsgQueueSendEx(hQ, m, 64, LW_OPTION_URGENT_0);
    /* 广播：把同一消息直投给所有正在等的接收者（不占槽） */
    API_MsgQueueSendEx(hQ, m, 64, LW_OPTION_BROADCAST);
}
/* 优先级编码：URGENT 置位 + (优先级<<4)（k_option.h:242~250，MsgQueueSendEx.c:171） */
```

**发送选项语义（MsgQueueSendEx.c:68~298 源码核实）**：ulOption=`LW_OPTION_DEFAULT`(0)→等价 Send2（:68~70）；`LW_OPTION_URGENT`→有等待者直投、无等待者按 `(ulOption>>4)&0xf` 优先级入队（:171~181），优先级 >7 返 ERROR_MSGQUEUE_OPTION；`LW_OPTION_BROADCAST`→把消息直投给**所有**等待接收者（多播、不占槽，:253~291）；两者同置时 URGENT 分支优先（注释明示不可同设，k_option.h:239）。

---

#### API_MsgQueueCreate — 建立消息队列｜MsgQueueCreate.c:52
原型：`LW_OBJECT_HANDLE API_MsgQueueCreate(CPCHAR pcName, ULONG ulMaxMsgCounter, size_t stMaxMsgByteSize, ULONG ulOption, LW_OBJECT_ID *pulId)`
- 参数：ulMaxMsgCounter 槽数上限、stMaxMsgByteSize 单条最大长（**决定槽步长与总堆开销**）、ulOption 等待序/打断等创建选项。返回：句柄/INVALID。ISR：拒绝。
- 注意：对象占 Event 池 1 槽 + MSGQUEUE 池 1 槽 + 堆缓冲（03 §1.1 池表）；同时申请 MSGQUEUE 对象与 Event 对象（Create.c:94~131）。

#### API_MsgQueueDelete — 删除消息队列｜MsgQueueDelete.c:45
原型：`ULONG API_MsgQueueDelete(LW_OBJECT_HANDLE *pulId)`
- 关句柄→双队列（收/发等待者）全踢 DELETE 标记→释放堆缓冲与对象。等待者醒来返 ERROR_MSGQUEUE_WAS_DELETED。ISR：拒绝。`*pulId` 清 0。

#### API_MsgQueueSend — 发送消息（非阻塞）｜MsgQueueSend.c:258
原型：`ULONG API_MsgQueueSend(LW_OBJECT_HANDLE ulId, const PVOID pvMsgBuffer, size_t stMsgLen)`
- = Send2(…, LW_OPTION_NOT_WAIT)（:263）——**队满立即返 ERROR_MSGQUEUE_FULL**（不是无限等）。ISR：允许。POSIX mq_send 的"阻塞变体"需显式 Send2。

#### API_MsgQueueSend2 — 发送消息（可阻塞）｜MsgQueueSend.c:54
原型：`ULONG API_MsgQueueSend2(LW_OBJECT_HANDLE ulId, const PVOID pvMsgBuffer, size_t stMsgLen, ULONG ulTimeout)`
- 语义：stMsgLen>容量 → ERROR_MSGQUEUE_MSG_LEN（:120~125）；有接收者等待→直投（拷贝一次并唤醒队首接收者，:127~169）；有空间→`_MsgQueuePut` 尾插优先级 7 链（:171~177）；队满→NOT_WAIT 或 **ISR** 返 ERROR_MSGQUEUE_FULL，否则阻塞登记 Q1（:189~209），唤醒后 `__re_send` 重试。
- ISR：**允许**（满+ISR→FULL，:180~185，坑 6）。pvMsgBuffer=NULL/stMsgLen=0 → MSG_NULL/MSG_LEN 错（SendEx2 路径 :76~85）。

#### API_MsgQueueSendEx — 带选项发送（非阻塞）｜MsgQueueSendEx.c:314
原型：`ULONG API_MsgQueueSendEx(LW_OBJECT_HANDLE ulId, const PVOID pvMsgBuffer, size_t stMsgLen, ULONG ulOption)`
- = SendEx2(…, LW_OPTION_NOT_WAIT, ulOption)（:320）。ulOption 见族级说明（DEFAULT/URGENT_0..7/BROADCAST）。ISR：允许（非阻塞）。

#### API_MsgQueueSendEx2 — 带选项发送（可阻塞）｜MsgQueueSendEx.c:47
原型：`ULONG API_MsgQueueSendEx2(LW_OBJECT_HANDLE ulId, const PVOID pvMsgBuffer, size_t stMsgLen, ULONG ulTimeout, ULONG ulOption)`
- 语义见族级说明与 Send2（DEFAULT 直接转 Send2 :68~70）；URGENT 直投失败（接收者缓冲小且无 NOERROR）→ `__re_send` 重试直到入队（:138~166）；BROADCAST 逐个直投全部等待接收者并以 ACT_OTHER 唤醒（:253~291）。选项非法（非 DEFAULT/URGENT/BROADCAST）返 ERROR_MSGQUEUE_OPTION（:293~298）。ISR：允许（仅队列满分支受 timeout 影响；阻塞分支 ISR 下等同 NOT_WAIT→FULL，见 Send2 路径）。

#### API_MsgQueueReceive — 接收消息（默认截断）｜MsgQueueReceive.c:56（def :74 区）
原型：`ULONG API_MsgQueueReceive(LW_OBJECT_HANDLE ulId, PVOID pvMsgBuffer, size_t stMaxByteSize, size_t *pstMsgLen, ULONG ulTimeout)`
- 内部以 `LW_OPTION_NOERROR` 为接收选项（MsgQueueReceive.c:146 区登记 `TCB_ulRecvOption`，k_option.h:236~237"默认接收为此选项"）——消息大于缓冲**自动截断**，`*pstMsgLen` 报实际拷贝长（_MsgQueueLib.c:91~94）。
- 返回：ERROR_NONE（含截断）/ERROR_THREAD_WAIT_TIMEOUT / ERROR_MSGQUEUE_WAS_DELETED / 参数错（MSG_NULL）。ISR：**拒绝**。
- 注意（坑 10）：空队列阻塞时把"目标缓冲+容量+长度槽"登记在**自身 TCB**（:197~210），直投发送者按登记值拷贝——阻塞期间改缓冲/缩容量无效且危险；队列有消息时同锁内唤醒一个 Q1 等待发送者补槽（:148~172）。

#### API_MsgQueueReceiveEx — 接收消息（选项显式）｜MsgQueueReceive.c:292
原型：`ULONG API_MsgQueueReceiveEx(LW_OBJECT_HANDLE ulId, PVOID pvMsgBuffer, size_t stMaxByteSize, size_t *pstMsgLen, ULONG ulTimeout, ULONG ulOption)`
- ulOption=0：消息超缓冲**不截断**返 E2BIG（:375~378 区/收尾重试路径 :491~492）；ulOption=LW_OPTION_NOERROR：截断语义同 Receive。`pstMsgLen` 可 NULL（内部临时槽，:325~327）。ISR：拒绝。

#### API_MsgQueueTryReceive — 无阻塞接收｜MsgQueueTryReceive.c:43
原型：`ULONG API_MsgQueueTryReceive(LW_OBJECT_HANDLE ulId, PVOID pvMsgBuffer, size_t stMaxByteSize, size_t *pstMsgLen)`
- 有消息即取（默认截断语义同 Receive，_MsgQueueGet 自带 min 截断）+ 唤醒一个 Q1 发送者；空队返 ERROR_THREAD_WAIT_TIMEOUT（:129~133）。ISR：允许（无头检、无切换）。

#### API_MsgQueueFlush — 唤醒收发双方全部等待者｜MsgQueueFlush.c:203
原型：`ULONG API_MsgQueueFlush(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- Q0（收）与 Q1（发）等待者全部成功路径唤醒，输出总解锁数。ISR：允许（无头检）。

#### API_MsgQueueFlushSend — 唤醒发送等待者｜MsgQueueFlush.c:42
原型：`ULONG API_MsgQueueFlushSend(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- 只踢 Q1（因队满阻塞的发送者，:42 起）。被踢发送者唤醒后 `__re_send` 重试，可能再次队满（语义为再等/再失败，03 §3.4）。ISR：允许。

#### API_MsgQueueFlushReceive — 唤醒接收等待者｜MsgQueueFlush.c:122
原型：`ULONG API_MsgQueueFlushReceive(LW_OBJECT_HANDLE ulId, ULONG *pulThreadUnblockNum)`
- 只踢 Q0（空队列阻塞的接收者，成功路径，非删除）。ISR：允许。

#### API_MsgQueueClear — 清空消息与节点池｜MsgQueueClear.c:40
原型：`ULONG API_MsgQueueClear(LW_OBJECT_HANDLE ulId)`
- 清掉全部在队消息并重建空闲节点链与 uiMap（→ _MsgQueueLib.c:38~60）；**不唤醒任何等待者**。ISR：允许（纯缓冲操作）。

#### API_MsgQueueStatus — 查询队列状态｜MsgQueueStatus.c:45
原型：`ULONG API_MsgQueueStatus(LW_OBJECT_HANDLE ulId, ULONG *pulMaxMsgNum, ULONG *pulCounter, size_t *pstMsgLen, ULONG *pulOption, ULONG *pulThreadBlockNum)`
- 输出：槽上限、在队消息数、**最近一条消息长度**、创建选项、等待者总数（收+发）。均可 NULL。ISR：允许。

#### API_MsgQueueStatusEx — 查询队列状态（扩展）｜MsgQueueStatusEx.c:44
原型：`ULONG API_MsgQueueStatusEx(LW_OBJECT_HANDLE ulId, ULONG *pulMaxMsgNum, ULONG *pulCounter, size_t *pstMsgLen, ULONG *pulOption, ULONG *pulThreadBlockNum, size_t *pstMaxMsgLen)`
- 多输出单条消息最大长度（创建参数，用于算 E2BIG 边界）。ISR：允许。

#### API_MsgQueueGetName — 取队列名｜MsgQueueGetName.c:42
原型：`ULONG API_MsgQueueGetName(LW_OBJECT_HANDLE ulId, PCHAR pcName)`
- 同 GetName 家族语义。ISR：拒绝。

#### API_MsgQueueShow — 打印队列信息｜kernel/show/MsgQueueShow.c:40
原型：`ULONG API_MsgQueueShow(LW_OBJECT_HANDLE ulId)`
- 调试打印（内部调 GetName+StatusEx，show/MsgQueueShow.c:56~58）。ISR：不宜。

---

## 7. 事件标志组族 EventSet（10 条）

**族定位**：32 位事件位 + 掩码多条件等待（独立对象池 500，kernel_cfg.h:39；**不是 Event**，03 §2.2）。等待类型（k_option.h:261~264，取 `ulOption & 0x0F`）：WAIT_SET_ALL(2)/SET_ANY(3)/CLR_ALL(0)/CLR_ANY(1)；消费语义：`LW_OPTION_EVENTSET_RESET`(0x80) 唤醒时清掉**实际满足位**、`RESET_ALL`(0x100) 清全部、不置则不清（EventSetGet.c:148~159 等）；`RETURN_ALL`(0x40) 使 `*pulEvent` 返回全部当前事件而非匹配位（宏定义 EventSetGet.c:44~54）。置/清事件 API 用 `LW_OPTION_EVENTSET_SET`(1)/`CLR`(0)（k_option.h:274~275）。等待节点是 API 栈帧局部变量（坑 11）。

**族级示例（语义级）——多条件任务启动闸门**：

```c
#include <SylixOS.h>
#define EVT_CFG_DONE   LW_OPTION_EVENT_0     /* 配置就绪 */
#define EVT_DATA_RDY   LW_OPTION_EVENT_1     /* 数据到达 */
#define EVT_SHUTDOWN   LW_OPTION_EVENT_31    /* 停机 */
static LW_OBJECT_HANDLE  hEs;

static VOID  worker (VOID *arg) {
    ULONG  ulGot;
    /* 多条件：CFG 与 DATA 全部就绪才开工；消费（RESET）掉已满足位 */
    ULONG ulErr = API_EventSetGetEx(hEs,
                                    EVT_CFG_DONE | EVT_DATA_RDY,
                                    LW_OPTION_EVENTSET_WAIT_SET_ALL |
                                    LW_OPTION_EVENTSET_RESET,
                                    LW_OPTION_WAIT_INFINITE, &ulGot);
    /* 任一条件到（ANY）也可：...WAIT_SET_ANY | RESET... */
    for (;;) {
        ulErr = API_EventSetGetEx(hEs, EVT_SHUTDOWN,
                                  LW_OPTION_EVENTSET_WAIT_SET_ANY,
                                  LW_OPTION_WAIT_INFINITE, &ulGot);
        if (ulErr == ERROR_NONE) break;          /* 停机位被置 */
    }
}
static VOID  cfg_isr (VOID) {                    /* ISR 侧置位（允许） */
    API_EventSetSet(hEs, EVT_CFG_DONE, LW_OPTION_EVENTSET_SET);
}
```
**多播语义**：Set/Clr 后遍历等待线表，凡掩码满足者逐个 `_EventSetThreadReady` 唤醒（EventSetSet.c:105~159，D5）——**一次 Set 可唤醒多个不同条件组的等待者**；等待者的栈帧等待节点在唤醒后即失效，等待期间该线程栈必须稳定（坑 11）。

---

#### API_EventSetCreate — 建立事件集｜EventSetCreate.c:49
原型：`LW_OBJECT_HANDLE API_EventSetCreate(CPCHAR pcName, ULONG ulInitEvent, ULONG ulOption, LW_OBJECT_ID *pulId)`
- ulInitEvent 初始事件位；ulOption 创建选项（等待序不适用——EventSet 线表扫描无 FIFO/PRIORITY 之分；`LW_OPTION_SIGNAL_INTER` 用于 GetEx 阻塞可打断，EventSetGet.c:251~255 读的是**创建选项**）。返回：句柄/INVALID。ISR：拒绝。

#### API_EventSetDelete — 删除事件集｜EventSetDelete.c:46
原型：`ULONG API_EventSetDelete(LW_OBJECT_HANDLE *pulId)`
- 关句柄+全踢等待者（DELETE 标记）——GetEx 阻塞者醒来返 ERROR_EVENTSET_WAS_DELETED（EventSetGet.c:302~305）。ISR：拒绝。`*pulId` 清 0。

#### API_EventSetGet — 等待事件（基本）｜EventSetGet.c:324
原型：`ULONG API_EventSetGet(LW_OBJECT_HANDLE ulId, ULONG ulEvent, ULONG ulOption, ULONG ulTimeout)`
- = GetEx(…, pulEvent=LW_NULL)（:330）——拿不到"实际事件"。ISR：拒绝（包装自 GetEx 头检）。

#### API_EventSetGetEx — 等待事件（扩展，带结果）｜EventSetGet.c:73
原型：`ULONG API_EventSetGetEx(LW_OBJECT_HANDLE ulId, ULONG ulEvent, ULONG ulOption, ULONG ulTimeout, ULONG *pulEvent)`
- 等待类型取 `ulOption&0x0F`；非法（>3）返 ERROR_EVENTSET_WAIT_TYPE（:236~239）。立即满足与唤醒路径均按 RESET/RESET_ALL 消费；`*pulEvent` 输出（RETURN_ALL 时=当前全集，否则=匹配位集，宏 :44~54）。阻塞中对象被删→ERROR_EVENTSET_WAS_DELETED；超时→ERROR_THREAD_WAIT_TIMEOUT；创建选项带 SIGNAL_INTER→EINTR（:251~255）。pulEvent 可 NULL。ISR：**拒绝**（:97~101）。
- 注意（坑 11）：等待节点 `LW_CLASS_EVENTSETNODE esnNode` 是函数栈局部量（:80），等待期间栈帧必须存活；**不要**在"将死/可迁移"的栈语义里调用。

#### API_EventSetTryGet — 无阻塞取事件（基本）｜EventSetTryGet.c:207
原型：`ULONG API_EventSetTryGet(LW_OBJECT_HANDLE ulId, ULONG ulEvent, ULONG ulOption)`
- = TryGetEx(…, LW_NULL)。ISR：允许。

#### API_EventSetTryGetEx — 无阻塞取事件（扩展）｜EventSetTryGet.c:64
原型：`ULONG API_EventSetTryGetEx(LW_OBJECT_HANDLE ulId, ULONG ulEvent, ULONG ulOption, ULONG *pulEvent)`
- 条件满足即消费并返回（RESET 语义同 GetEx）；不满足返 ERROR_THREAD_WAIT_TIMEOUT（`__EVENTSET_NOT_READY` 宏，EventSetTryGet.c 同 Get 头宏）；非法等待类型返 ERROR_EVENTSET_WAIT_TYPE（:189~192）。ISR：**允许**（无头检、无阻塞）。

#### API_EventSetSet — 置/清事件并唤醒｜EventSetSet.c:43
原型：`ULONG API_EventSetSet(LW_OBJECT_HANDLE ulId, ULONG ulEvent, ULONG ulOption)`
- ulOption 仅 `LW_OPTION_EVENTSET_SET`(1)/`LW_OPTION_EVENTSET_CLR`(0)，其它返 ERROR_EVENTSET_OPTION（:88~103）；然后遍历线表按各等待者掩码多播唤醒（:105~159）。ISR：允许。注意：CLR 也能唤醒"等清零位"的线程（CLR_ALL/ANY 条件在 CLR 后满足）。

#### API_EventSetStatus — 查事件集状态｜EventSetStatus.c:41
原型：`ULONG API_EventSetStatus(LW_OBJECT_HANDLE ulId, ULONG *pulEvent, ULONG *pulOption)`
- 输出当前 32 位事件值与创建选项（pulOption 标注"扩展功能"，可 NULL）。ISR：允许。

#### API_EventSetGetName — 取事件集名｜EventSetGetName.c:43
原型：`ULONG API_EventSetGetName(LW_OBJECT_HANDLE ulId, PCHAR pcName)`
- 同 GetName 家族。ISR：拒绝。

#### API_EventSetShow — 打印事件集信息｜kernel/show/EventSetShow.c:40
原型：`ULONG API_EventSetShow(LW_OBJECT_HANDLE ulId)`
- 调试打印（内部调 Status+GetName，show/EventSetShow.c:47~51）。ISR：不宜。

---

## 8. 等待变量锁族 Vutex（4 条，实现目录例外）

**族定位**：以变量**物理地址**为键的条件等待设施（1024 桶哈希，vutexLib.c:26~27；虚→物转换后哈希，跨进程共享物理页天然同链，03 §3.5/§4 D12）。语义是"条件等待"而非互斥：PendEx 等"变量满足比较条件"，PostEx 改值并唤醒。比较条件 9 种（k_option.h:319~328）。**用户态 fastlock/pthread 快速锁的阻塞底层**：posix/fastlock/{mutex,cond,rwlock,semaphore}.c 以 `sys_atomic_vutex(plock)` 取变量地址调 PendEx/PostEx（fastlock/mutex.c:306/433/510/565 等）——快速锁协议主体在用户库侧，本仓库只见内核支撑（03 §8 不确定点 8）。

**简注示例（语义级）——内核态等值/条件变量（fastlock 语义见 04 使用手册 POSIX 卷）**：

```c
#include <SylixOS.h>
static volatile INT  g_flag;      /* 必须真实共享（跨进程须落共享物理页）、
                                     32 位对齐原子访问（LW_ACCESS_ONCE 读） */
static VOID  waiter (VOID *arg) {
    /* 等 g_flag 变为 1（EQU）；超时 1000 tick */
    INT iRet = API_VutexPendEx((INT *)&g_flag, LW_OPTION_VUTEX_EQU, 1, 1000);
    if (iRet == ERROR_NONE)   { /* 值到达被唤醒 */ }
    else if (iRet == 1)       { /* 被 WAKEALL 唤醒：需自行重验条件 */ }
    /* PX_ERROR(<0)：超时/ISR/EFAULT/EINTR(SIGNAL_INTER) */
}
static VOID  signaler (VOID *arg) {
    g_flag = 1;                                    /* 先写值 */
    API_VutexPostEx((INT *)&g_flag, 1, 0);          /* 后唤醒（非 WAKEALL 且值相同会短路，
                                                       要"每次必醒"用 DEEPWAKE，坑 12） */
}
```

---

#### API_VutexPendEx — 条件等待变量｜kernel/vutex/vutex.c:43
原型：`INT API_VutexPendEx(INT *piVar, INT iCompare, INT iDesired, ULONG ulTimeout)`
- iCompare：EQU/NOT_EQU/LESS/LESS_EQU/GREATER/GREATER_EQU/AND(掩码全1)/OR(掩码任一)/NOT(掩码全0)（k_option.h:319~327），可或 `LW_OPTION_VUTEX_SIGNAL_INTER`(0x40000000，:328) 使信号打断返 EINTR（vutex.c:63~68 拆位、:121~124）。
- 返回：`ERROR_NONE`=条件满足被唤醒、`1`=WAKEALL 唤醒（需自行重验，:140）、`PX_ERROR`(负值)=错误（超时 ERROR_THREAD_WAIT_TIMEOUT 语义经 errno；piVar=NULL/物理地址无效→EFAULT，:53~56/:97~101）。
- 语义：入口先 `LW_ACCESS_ONCE` 快读判断（已满足立即返，:71~78），入内核后二次确认（:81~85）→ 虚转物 → 挂桶等（值+比较条件随 TCB_vutex 上下文登记）→ 调度切走。
- ISR：**拒绝**（:58~61 头检 + 头注）。注意：变量须为原子可读的共享 INT（双保险依赖它）；等待期间不登记缓冲等额外上下文。

#### API_VutexPend — 简单等值等待｜kernel/vutex/vutex.c:155
原型：`INT API_VutexPend(INT *piVar, INT iDesired, ULONG ulTimeout)`
- = PendEx(piVar, LW_OPTION_VUTEX_EQU, iDesired, ulTimeout)（:158）。ISR：拒绝（继承自 Ex）。

#### API_VutexPostEx — 改值并唤醒｜kernel/vutex/vutex.c:173
原型：`INT API_VutexPostEx(INT *piVar, INT iValue, INT iFlags)`
- iFlags（k_option.h:331~333）：`FLAG_WAKEALL`(1)=不判条件全唤醒；`FLAG_DONTSET`(2)=只唤醒不改值；`FLAG_DEEPWAKE`(4)=跳过"值已等于 iValue 则短路"优化。
- 语义：非 WAKEALL 且非 DEEPWAKE 时若现值==iValue 直接返 ERROR_NONE（不唤醒，:189~193——Post 不保证通知已发生的变更，坑 12）；否则内核内虚转物（失败 EFAULT）→ 非 DONTSET 先写值 + `KN_SMP_WMB`（:219~222）→ 桶链上按条件/WAKEALL 逐个出链唤醒。
- 返回：唤醒线程数（无等待者 0）。ISR：**拒绝**（:184~187）。注意：DONTSET 用于"值已由发送方写过、只做广播"的场景（fastlock 解锁即 DONTSET 常见，见 posix/fastlock/semaphore.c:334）。

#### API_VutexPost — 简单改值唤醒｜kernel/vutex/vutex.c:242
原型：`INT API_VutexPost(INT *piVar, INT iValue)`
- = PostEx(piVar, iValue, 0)（:245）。ISR：拒绝（继承自 Ex）。注意：flags=0 意味着存在"值相同短路"，确定要通知就用 PostEx+DEEPWAKE。

---

## 9. 原子操作族 Atomic（24 条，registry vol=3）

**族定位**：arch 层原子原语封装（KernelAtomic.c），无内核锁、无调度依赖，**ISR/任务上下文均可用**（64 位原子在 32 位 arch 上的中断安全性取决于 arch 层 LLSC/关中断实现，仓库 arch/ 各异，未逐一核对——见 §12 诚实清单）。32 位操作数 `atomic_t`、64 位 `atomic64_t`。**注意语义**：运算类返回的是**操作后的结果**（Add/Sub/Inc/Dec/And/Nand/Or/Xor）；`Swp` 返回**交换前旧值**；`Cas` 返回**读到的旧值**——与 iOldVal 相等即 CAS 成功（文件头注 KernelAtomic.c:327）；`Set/Get` 分别为写/读。除 API_AtomicSet（NULL 静默忽略）外，操作数指针为 NULL 时 `_ErrorHandle(EINVAL)` 并返 PX_ERROR。

**族级示例（语义级）——无锁引用计数 + CAS 轻量自旋**：

```c
#include <SylixOS.h>
static atomic_t  g_ref;                      /* 引用计数（ISR 也增/减，原子安全） */
static atomic_t  g_flag = {0};               /* 轻量自旋标志（临界区极短时） */

static INT  ref_get (VOID)   { return API_AtomicInc(&g_ref); }        /* 返回新值 */
static INT  ref_put (VOID)   { return API_AtomicDec(&g_ref); }

static VOID  tiny_cs_enter (VOID) {
    while (API_AtomicCas(&g_flag, 0, 1) != 0) { /* 旧值==0 才成功（返回值==iOldVal 判定） */
        /* 忙等；不适用长临界区/优先级反转场景——长区用 SemM 或 SpinLock */
    }
}
static VOID  tiny_cs_exit (VOID) {
    API_AtomicSet(0, &g_flag);
}
```

---

（条目以下统一实现文件 `R/kernel/interface/KernelAtomic.c`，行号为 registry 入口行；"运算返新值"指 Add/Sub/Inc/Dec/And/Nand/Or/Xor；"NULL→PX_ERROR"指 patomic 为 NULL 时 `_ErrorHandle(EINVAL)` 并返 PX_ERROR。ISR 适用：32 位全部允许；64 位标注 \* 者以 arch 层实现为准——见 §12 不确定点 3。）

#### API_AtomicAdd — 原子加｜KernelAtomic.c:53
`INT API_AtomicAdd(INT iVal, atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicSub — 原子减｜KernelAtomic.c:80
`INT API_AtomicSub(INT iVal, atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicInc — 原子 +1｜KernelAtomic.c:106
`INT API_AtomicInc(atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicDec — 原子 -1｜KernelAtomic.c:132
`INT API_AtomicDec(atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicAnd — 原子与｜KernelAtomic.c:159
`INT API_AtomicAnd(INT iVal, atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicNand — 原子与非｜KernelAtomic.c:186
`INT API_AtomicNand(INT iVal, atomic_t *patomic)` — `~(旧值&iVal)` 语义（arch 级）；返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicOr — 原子或｜KernelAtomic.c:213
`INT API_AtomicOr(INT iVal, atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicXor — 原子异或｜KernelAtomic.c:240
`INT API_AtomicXor(INT iVal, atomic_t *patomic)` — 返新值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicSet — 原子写｜KernelAtomic.c:267
`VOID API_AtomicSet(INT iVal, atomic_t *patomic)` — 无返回；patomic=NULL 静默忽略（唯一无错误报告的原子 API）。

#### API_AtomicGet — 原子读｜KernelAtomic.c:283
`INT API_AtomicGet(atomic_t *patomic)` — 返当前值；ISR 允许；NULL→PX_ERROR。

#### API_AtomicSwp — 原子交换｜KernelAtomic.c:304
`INT API_AtomicSwp(INT iVal, atomic_t *patomic)` — 写入 iVal，返**旧值**；ISR 允许；NULL→PX_ERROR。

#### API_AtomicCas — 原子比较交换｜KernelAtomic.c:332
`INT API_AtomicCas(atomic_t *patomic, INT iOldVal, INT iNewVal)` — 旧值==iOldVal 时写入 iNewVal，返**读到的旧值**（==iOldVal 即成功判定，头注 KernelAtomic.c:327）；ISR 允许；NULL→PX_ERROR。

#### API_Atomic64Add — 原子加（64 位）｜KernelAtomic.c:359
`INT64 API_Atomic64Add(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Sub — 原子减（64 位）｜KernelAtomic.c:386
`INT64 API_Atomic64Sub(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Inc — 原子 +1（64 位）｜KernelAtomic.c:412
`INT64 API_Atomic64Inc(atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Dec — 原子 -1（64 位）｜KernelAtomic.c:438
`INT64 API_Atomic64Dec(atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64And — 原子与（64 位）｜KernelAtomic.c:465
`INT64 API_Atomic64And(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Nand — 原子与非（64 位）｜KernelAtomic.c:492
`INT64 API_Atomic64Nand(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Or — 原子或（64 位）｜KernelAtomic.c:519
`INT64 API_Atomic64Or(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Xor — 原子异或（64 位）｜KernelAtomic.c:546
`INT64 API_Atomic64Xor(INT64 i64Val, atomic64_t *patomic64)` — 返新值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Set — 原子写（64 位）｜KernelAtomic.c:573
`VOID API_Atomic64Set(INT64 i64Val, atomic64_t *patomic64)` — 无返回；NULL 静默忽略。

#### API_Atomic64Get — 原子读（64 位）｜KernelAtomic.c:597
`INT64 API_Atomic64Get(atomic64_t *patomic64)` — 返当前值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Swp — 原子交换（64 位）｜KernelAtomic.c:618
`INT64 API_Atomic64Swp(INT64 i64Val, atomic64_t *patomic64)` — 返旧值；ISR 允许\*；NULL→PX_ERROR。

#### API_Atomic64Cas — 原子比较交换（64 位）｜KernelAtomic.c:646
`INT64 API_Atomic64Cas(atomic64_t *patomic64, INT64 i64OldVal, INT64 i64NewVal)` — 返旧值（==i64OldVal 即成功）；ISR 允许\*；NULL→PX_ERROR。

**族注意**：NULL 指针路径返 PX_ERROR 前会触发 EINVAL 调试句柄——别把 PX_ERROR 当合法运算结果；Cas/Swp 的返回值是"旧值"语义，判断成功用"返回值==期望旧值"，不要用返回码。

---

## 10. 应用自旋锁族 Spin（13 条；registry 族名 Spin，vol=3）

**归属声明**：本族 registry 归属 vol3/Spin；旧版曾因 `API_Spinlock` 前缀拼写错误被归入 "Spi"/vol6，现已修正，vol6（设备与总线卷）不再重复收录。族拼写特例：`API_SpinDestory`（registry 原文，非 Destroy，doclint 基准）。

**族定位**：spinlock_t（TCB 可重入 + 票据自旋，k_ptype.h:471~487，03 §4 D10）的 API 薄封装（KernelSpinlock.c 全部经 `LW_SPIN_*` 宏）。**语义靠规约而非机制**（k_spinlock.h:38~74 注释）：先取应用锁、后取内核锁；QUICK 锁内不能有激活/改状态操作；自旋期间禁止调度。持有者总在运行（关中断+自旋）→ 无调度级优先级反转，但有 ISR/持锁顺序死锁面（k_spinlock.h:57~69 注释自陈，03 §5）。

**族级示例（语义级）——ISR 与任务共享的寄存器缓冲**：

```c
#include <SylixOS.h>
static spinlock_t  g_sl;                      /* 驱动全局自旋锁 */
static INTREG      g_irq;

static VOID  drv_init (VOID) {
    API_SpinInit(&g_sl);                       /* 使用前必须初始化 */
}
static VOID  task_write (VOID *arg) {         /* 任务侧：带关中断取锁（与 ISR 侧互斥的关键） */
    API_SpinLockIrq(&g_sl, &g_irq);           /* 关本核中断 + 自旋取锁 */
    /* 写共享硬件寄存器 */
    API_SpinUnlockIrq(&g_sl, g_irq);          /* 释放 + 恢复中断 */
}
static VOID  hw_isr (VOID *arg) {             /* ISR 侧：中断已由硬件关，直接自旋取 */
    API_SpinLock(&g_sl);                       /* ISR 内不要再 LockIrq（中断本就关着，重入计
                                                 数安全但语义冗余）；若你的 ISR 嵌套开中断，则
                                                 必须与任务侧同用 Irq 变体配对 */
    /* 读状态寄存器 / 清中断 */
    API_SpinUnlock(&g_sl);
}
```
ISR 死锁纪律：**同一条自旋锁在任务侧必须用 LockIrq 关中断**，否则任务持锁中被本核中断抢占→ISR 自旋等同一把锁=死锁（k_spinlock.h:57~69）。Quick/UnlockQuick 只用于"锁内无激活任务、无调度发生"的临界区（LockQuick 头注 KernelSpinlock.c:173~176）。

---

#### API_SpinInit — 初始化自旋锁｜KernelSpinlock.c:51
原型：`INT API_SpinInit(spinlock_t *psl)`
- 初始化为未锁。psl=NULL → EINVAL。返回 ERROR_NONE。可 ISR（建锁应在使用前完成）。

#### API_SpinDestory — 销毁自旋锁（registry 原文拼写）｜KernelSpinlock.c:72
原型：`INT API_SpinDestory(spinlock_t *psl)`
- 实现为空操作（仅 NULL 检查；自旋锁无资源可释放，KernelSpinlock.c:72~81）。psl=NULL → EINVAL。

#### API_SpinLock — 自旋加锁｜KernelSpinlock.c:131
原型：`INT API_SpinLock(spinlock_t *psl)`
- `LW_SPIN_LOCK`：SMP 票据自旋/UP 关中断等效；TCB 可重入（同线程嵌套合法，需配对解锁）。获取失败自旋不返错。psl=NULL → EINVAL。

#### API_SpinUnlock — 自旋解锁｜KernelSpinlock.c:249
原型：`INT API_SpinUnlock(spinlock_t *psl)`
- 与 Lock 配对。psl=NULL → EINVAL。

#### API_SpinLockIrq — 关中断加锁｜KernelSpinlock.c:153
原型：`INT API_SpinLockIrq(spinlock_t *psl, INTREG *iregInterLevel)`
- 关本核中断并保存现场再取锁；`*iregInterLevel` 输出给 UnlockIrq。任务侧与 ISR 共享锁**必须**用此配对（见族示例）。

#### API_SpinUnlockIrq — 解锁并恢复中断｜KernelSpinlock.c:271
原型：`INT API_SpinUnlockIrq(spinlock_t *psl, INTREG iregInterLevel)`
- 解锁 + 按 LockIrq 保存的现场恢复中断。

#### API_SpinLockQuick — 关中断加锁（快速）｜KernelSpinlock.c:177
原型：`INT API_SpinLockQuick(spinlock_t *psl, INTREG *iregInterLevel)`
- 与 LockIrq 同型但**不承担调度出口义务**：锁内不得激活任务/改变任务状态（头注 KernelSpinlock.c:173~176），否则用 LockIrq。

#### API_SpinUnlockQuick — 解锁（快速）｜KernelSpinlock.c:293
原型：`INT API_SpinUnlockQuick(spinlock_t *psl, INTREG iregInterLevel)`
- 与 LockQuick 配对（不解锁即调度，k_spinlock.h:71~73 注释）。

#### API_SpinTryLock — 尝试加锁｜KernelSpinlock.c:198
原型：`INT API_SpinTryLock(spinlock_t *psl)`
- 取到返 ERROR_NONE；已锁返 EBUSY（不自旋）。

#### API_SpinTryLockIrq — 关中断尝试加锁｜KernelSpinlock.c:224
原型：`INT API_SpinTryLockIrq(spinlock_t *psl, INTREG *iregInterLevel)`
- TryLock + 关中断；失败返 EBUSY（**不**恢复中断现场——成功才应配 UnlockIrq）。

#### API_SpinIsLocked — 查询锁状态｜KernelSpinlock.c:91
原型：`BOOL API_SpinIsLocked(spinlock_t *psl)`
- 返回是否被锁（LW_TRUE/LW_FALSE）；psl=NULL → LW_FALSE。只读诊断用（调试助手 API_SpinUnlockWait 之外的状态观察，03 §6.3）。

#### API_SpinRestrict — 取当前 CPU 自旋次数（已失效）｜KernelSpinlock.c:37
原型：`ULONG API_SpinRestrict(VOID)`
- 功能已升级不可判断，恒返 0（KernelSpinlock.c:37~41，文件内头注自陈"已升级机制, 目前已不可判断"）。**不推荐用于任何逻辑**。

#### API_SpinUnlockWait — 等待锁解锁（调试）｜KernelSpinlock.c:110
原型：`INT API_SpinUnlockWait(spinlock_t *psl)`
- `LW_SPIN_UNLOCK_WAIT`：忙等至解锁（调试/诊断用途，03 §6.3 锁诊断）。psl=NULL → EINVAL。

---

## 11. 卷尾

### 11.1 POSIX 对照（sem_*/pthread_*/mq_* 在 SylixOS 的映射）

| POSIX 面 | SylixOS 实现层 | 内核 API 映射（证据） | 说明 |
|---|---|---|---|
| `sem_init`/`sem_open`/`sem_wait`/`sem_post` | posix/semaphore/semaphore.c | **SemaphoreC 族**：无名 sem_init→`API_SemaphoreCCreate`（semaphore.c:161）；命名 sem_open→`API_SemaphoreCCreateEx` + 私有数据挂 pxsem（:336~387）；sem_wait→`API_SemaphoreCPend`（:690）、sem_trywait→`API_SemaphoreCTryPend`（:720）；关闭/回收→`API_SemaphoreCPrivDataGet`(:387) + `API_SemaphoreDelete`（:416/:648）；注册表内部锁为 **SemM**（:84 pseminit） | **对象类号**：直接复用内核 `_OBJECT_SEM_C` 句柄（无独立 PX 信号量对象类/池）；posix 信号量计数=内核 SemC 计数，无上限自动截断 |
| `sem_post` 的 ISR 性 | 同上 | 内核 CPend 阻塞面在任务侧；post 允许中断 | posix 层自身不进 ISR（有锁），驱动 ISR 通知用原生 SemB/C post |
| `pthread_mutex_*` | posix/fastlock/mutex.c | **fastlock + Vutex**：`API_VutexPendEx(sys_atomic_vutex(plock), …)`（mutex.c:306/433/510）、`API_VutexPostEx`（:565） | 快速锁状态字协议主体在用户态库侧（03 §5/§8 不确定点 8）；内核侧只提供"按变量物理地址阻塞/唤醒"；fastlock 不是内核 SemM 的 POSIX 包装 |
| `pthread_cond_*` | posix/fastlock/cond.c | 同上模式（cond.c 用 vutex 变量条件 + 广播唤醒，WAKEALL 语义对应 `LW_OPTION_VUTEX_FLAG_WAKEALL`） | 条件变量"值条件"由用户协议解释 |
| `pthread_rwlock_*` | posix/fastlock/rwlock.c | 同上模式 | — |
| POSIX 信号量替代 fastlock 版本 | posix/fastlock/semaphore.c | `API_VutexPendEx`（:144/:228/:284）、`PostEx` DONTSET（:334/:367） | 另一条 sem 实现线（用户态快速锁式），与 posix/semaphore 内核 SemC 线并存 |
| `mq_open`/`mq_send`/`mq_receive` | posix/mqueue/ | **不**走内核 MsgQueue 族：自建 **`_OBJECT_PX_MSGQUEUE`** 对象类（mqueue.c:622 等 `_MakeObjectId`）+ 独立池 `LW_CFG_POSIX_MAX_MSGQUEUES` + `__PX_MSG_FILE` 文件语义（mqueueLib.c:36/:192） | 原生 MsgQueue 族（§6）供内核/驱动/原生应用；POSIX mqueue 带文件描述符/通知语义，为独立实现线——需要 mq_* 行为请查 POSIX 卷，本卷不展开 |
| 内核"信号量/队列句柄" | — | `LW_OBJECT_HANDLE` 内编码类号（_OBJECT_SEM_B/C/M/RW、_OBJECT_MSGQUEUE、_OBJECT_EVENT_SET），GetIndex/GetClass 分解 | 对象句柄通用机制见 01-总体 §3.3；Semaphore 族（§5）即利用类号分发的通用入口 |

### 11.2 选项位速查（创建/发送/等待选项 → 语义；行号 = k_option.h）

| 选项 | 值 | 行 | 语义 |
|---|---|---|---|
| LW_OPTION_NOT_WAIT / WAIT_INFINITE / WAIT_A_TICK / WAIT_A_SECOND | 0 / ULONG_MAX / 1 / CLOCKS_PER_SEC | 168~172 | 阻塞 API 的 ulTimeout 三态与快捷值 |
| LW_OPTION_WAIT_PRIORITY / WAIT_FIFO | 0x10000 / 0 | 178~179 | 等待排序（创建固化；0 值=对偶） |
| LW_OPTION_DELETE_SAFE / DELETE_UNSAFE | 0x20000 / 0 | 185~186 | 持锁线程进安全模式不可删（非 GLOBAL 剥除） |
| LW_OPTION_SIGNAL_INTER / SIGNAL_UNINTER | 0x40000 / 0 | 192~193 | 阻塞可被信号打断返 EINTR（Sem 创建选项，EventSet 同用创建选项） |
| LW_OPTION_INHERIT_PRIORITY / PRIORITY_CEILING | 0x80000 / 0 | 199~200 | SemM 治理算法：PIP/默认 PCP（0 值） |
| LW_OPTION_NORMAL / ERRORCHECK / RECURSIVE | 0x100000 / 0x200000 / 0 | 206~208 | 递归检查策略（SemM/RW 写锁；NORMAL 不推荐） |
| LW_OPTION_SRTPE_MUTEX | 0x1000000 | 214 | 用户态互斥标识（容器回收钩子按此扫描） |
| LW_OPTION_MUTEX_KERNEL | WAIT_PRIORITY\|INHERIT\|DELETE_SAFE\|GLOBAL | 220~223 | 内核/驱动 SemM 推荐组合 |
| LW_OPTION_RW_PREFER_READER / PREFER_WRITER | 0 / 0x400000 | 229~230 | RW 释放侧偏好（获取侧读者永远让写者） |
| LW_OPTION_NOERROR | 0x400000 | 236~237 | 接收缓冲不足自动截断（Receive 默认） |
| LW_OPTION_URGENT / URGENT_0..7 | 0x01 / 0x01..0x71 | 242~250 | 消息队列优先级发送（0 最高/7 最低，`(v>>4)&0xf`） |
| LW_OPTION_BROADCAST | 0x02 | 252 | 消息广播给全部等待接收者（与 URGENT 不同设） |
| LW_OPTION_EVENTSET_WAIT_CLR_ALL/ANY、SET_ALL/ANY | 0/1/2/3 | 261~264 | EventSet 等待类型（取 `ulOption&0x0F`） |
| LW_OPTION_EVENTSET_RETURN_ALL / RESET / RESET_ALL | 0x40/0x80/0x100 | 266~268 | 返回全部事件位 / 唤醒时消费满足位 / 清全部 |
| LW_OPTION_EVENTSET_SET / CLR | 1 / 0 | 274~275 | Set API 置位/清位 |
| LW_OPTION_EVENT_0..31 / EVENT_ALL | 0x1..0x80000000 / 0xffffffff | 281~313 | 事件位命名与全位掩码 |
| LW_OPTION_VUTEX_EQU..OR（9 比较）+ SIGNAL_INTER | 0~8 / 0x40000000 | 319~328 | PendEx 比较条件；信号打断 |
| LW_OPTION_VUTEX_FLAG_WAKEALL / DONTSET / DEEPWAKE | 0x1/0x2/0x4 | 331~333 | PostEx：全唤醒/不改值/免短路 |
| LW_OPTION_OBJECT_GLOBAL（SRTPE 构建=0 被禁）/ OBJECT_SRTP_SHARED | 0x80000000 / 0x20000000 | 49/51、56 | 内核对象全局性（驱动必用 GLOBAL）；跨容器共享豁免位 |
| LW_OPTION_DEFAULT / NONE | 0 | 37~38 | 默认选项（SendEx 族=普通发送） |

### 11.3 与设计篇/其它卷链接

- 本卷语义上游：`docs/03-设计/03-同步互斥与IPC设计.md` §3（流程①~⑤）、§4（D1~D12）、§6（配置/选择矩阵/调试/坑 1~13）、§8（诚实清单）。
- 阻塞登记/唤醒切点与调度域：`docs/03-设计/02-线程与调度设计.md`（状态位/就绪环/差分链）；句柄与对象池通用机制：01-总体 §3.3；tick 超时扫描：05 卷。
- 互斥 owner 死亡回收/容器边界：`docs/03-设计/07-进程与容器设计.md`（SRTPE）；用户态 fastlock/pthread/mqueue：POSIX 卷（手册 07/08 规划）。
- 选项/宏值出处：`kernel/include/k_option.h`、错误常量 `kernel/include/k_error.h`、状态位/类型 `kernel/include/k_typemacro.h`、对象结构 `kernel/include/k_class.h`。

---

## 12. 不确定点与待确认事项（诚实清单）

1. **示例均为语义级编写，未在本仓库编译/运行验证**（SylixOS 构建需 RealEvo/BSP 环境）；不保证逐字可编译，**发布口径：建议工程侧编译验证**（与 00-文档集建设计划 §6 一致）。
2. **Spin 族的 ISR 适用性表述为"规约级"**：KernelSpinlock.c 无 ISR 头检；"任务侧必须 LockIrq 配对防 ISR 死锁"引自 k_spinlock.h:38~74/:57~69 注释，未做板级实测（03 §8 不确定点 7 同源）。
3. **Atomic 64 位 ISR 可用性标注 \***：KernelAtomic.c 在 MIPS LLSC nesting bug 变体下会关中断执行，其它 arch 走纯原子指令——各 arch 行为未逐文件核对（03 §5 预算口径同注）。
4. **Flush 系（Semaphore/MsgQueue）ISR 适用性**：实现无 ISR 头检，静态判定"允许"，但 Flush 关中断线性踢队——ISR 中使用需自行评估延迟预算（03 §5 最坏路径 2）。
5. **Registry 行号 vs 代码行号漂移风险**：条目"实现：文件:行"取自 api_registry.csv（2026-09-24 快照）；若事实库重跑后行号变化，需同步本卷（doclint 只校验标识符与路径，不校验行号，人工抽查）。
6. **EventSet Status 的 pulOption 语义**以"扩展功能"注释为准（EventSetStatus.c 头注），其精确输出内容未逐字段核对。
7. **posix 侧对照**（§11.1）只核对了调用点行级事实；pthread_cond/rwlock 与 fastlock 协议语义细节、mqueue 文件层行为属 POSIX 卷/07 篇范围，本卷不下结论。
8. **MOwnerRelease 的参数**为内核 TCB 指针（PLW_CLASS_TCB），文档明确标注"应用勿直接调用"；其精确回收边界见 03 §8 不确定点 3（非 SRTPE/非容器构建无自动回收）。

## 页脚

- **快照锚定声明**：本文档锚定仓库快照——SylixOS 3.9 / Longwing，2026-09-24；api_registry（1814 条基准）与 codegraph 索引同日；条目行号为 registry 入口行。
- **示例代码声明**：全部示例为语义级编写，**未在本仓库编译验证**；构建与运行验证在 RealEvo/BSP 工程侧进行。
- **取证边界声明**：条目签名、ISR 头检、错误返回均经源码逐条核实（Grep/Read 定位实现，证据行在条目内注明）；语义深挖引用 03 设计篇（其取证边界见该篇 §8）；未覆盖事项入 §12，不臆测。
- 编码说明：源码注释转码自 GBK；本卷引用中文注释处均以代码行为准交叉验证。
