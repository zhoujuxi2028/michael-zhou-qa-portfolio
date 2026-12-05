# 汇编视角看 MC/DC：`gw_classify` 的短路跳转

> 目的：把源码层的三条件判定和目标码对上，说明 MC/DC 的 4 条用例在汇编里各走哪条路径，以及为什么结构覆盖要在源码层定义。
> 复现：`bash scripts/asm-view.sh [--opt O0|O2] [--target aarch64-linux-gnu]`。以下为 2026-12-05 实测输出（Apple clang 21，摘录函数体核心指令，`#` 后为人工注释）；Ubuntu clang 18.1.3 条件跳转数一致。

## 一、源码判定

```c
if (is_malware > 0 && is_url_blocked > 0 && is_dlp > 0) {
    return GW_BLOCK;
}
return GW_ALLOW;
```

## 二、-O0：每个条件一条条件跳转

覆盖率构建（`scripts/cover.sh`）用的就是 `-O0`。

x86-64（`bash scripts/asm-view.sh`）：

```text
	cmpl	$0, -8(%rbp)      # C1: is_malware > 0 ?
	jle	LBB0_4            #   否 → 放行
	cmpl	$0, -12(%rbp)     # C2: is_url_blocked > 0 ?
	jle	LBB0_4            #   否 → 放行
	cmpl	$0, -16(%rbp)     # C3: is_dlp > 0 ?
	jle	LBB0_4            #   否 → 放行
	movl	$1, -4(%rbp)      # 拦截（GW_BLOCK）
	jmp	LBB0_5
LBB0_4:
	movl	$0, -4(%rbp)      # 放行（GW_ALLOW）
== 条件跳转指令数：3
```

AArch64（`bash scripts/asm-view.sh --target aarch64-linux-gnu`）结构相同，`subs` + `b.le` 三组，条件跳转数同为 3。

### 用例与跳转的对应

| 用例 | C1 C2 C3 | 第 1 个 `jle` | 第 2 个 `jle` | 第 3 个 `jle` | 结果 |
|------|:--------:|:-------------:|:-------------:|:-------------:|:----:|
| TC-011 | T T T | 不跳 | 不跳 | 不跳 | 拦截 |
| TC-012 | F T T | **跳** | — | — | 放行 |
| TC-013 | T F T | 不跳 | **跳** | — | 放行 |
| TC-014 | T T F | 不跳 | 不跳 | **跳** | 放行 |

| 观察 | 说明 |
|------|------|
| 短路求值看得见 | C1 为假时直接跳走，C2、C3 根本不执行；源码里的 `&&` 就是三条串联跳转 |
| 4 条用例让每条跳转都"跳"和"不跳"各一次 | 本例中目标码分支覆盖所需的用例集，恰好等于 MC/DC 用例集 |
| 这个等价不能推广 | 混合 `&&` / `\|\|` 或条件之间有耦合时，目标码分支覆盖与 MC/DC 一般不等价，不能互相替代 |

## 三、-O2：条件跳转消失

x86-64（`bash scripts/asm-view.sh --opt O2`）：

```text
	testl	%edi, %edi
	setg	%al               # C1 结果写入寄存器，不跳转
	testl	%esi, %esi
	setg	%cl               # C2
	andb	%al, %cl
	testl	%edx, %edx
	setg	%al               # C3
	andb	%cl, %al          # 三者按位与
	movzbl	%al, %eax
== 条件跳转指令数：0
```

AArch64（`--target aarch64-linux-gnu --opt O2`）：

```text
	cmp	w0, #0
	ccmp	w1, #0, #4, gt    # 条件比较链，没有跳转
	ccmp	w2, #0, #4, gt
	cset	w0, gt
== 条件跳转指令数：0
```

## 四、结论

| 结论 | 依据 |
|------|------|
| 结构覆盖要在源码层定义 | 同一判定，`-O0` 有 3 条条件跳转，`-O2` 为 0 条；若按目标码分支统计，`-O2` 下一条用例就是"100%" |
| 覆盖率构建与交付构建的优化级别可能不同 | 本项目覆盖率用 `-O0`；交付若用 `-O2`，要说明两者的差异，必要时补充目标码层面的分析 |
| 读汇编的价值在"对照"，不在"替代" | 用来确认短路求值、找出编译器生成而源码看不到的分支，不能代替源码层 MC/DC |

> 边界：本文只对比 clang 在 x86-64 / AArch64 上的输出，不涉及 DSP、单片机等嵌入式编译器；不同编译器、不同优化选项结果会不同，需按实际工具链复核。
