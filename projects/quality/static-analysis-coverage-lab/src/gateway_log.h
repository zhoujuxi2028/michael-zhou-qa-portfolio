#ifndef GATEWAY_LOG_H
#define GATEWAY_LOG_H

/*
 * 演示用被测对象：安全网关日志解析与判定。
 * ⚠️ 代码中刻意保留缺陷与不可达分支，用于静态分析与覆盖率演练，禁止直接复用。
 */

typedef enum {
    GW_ALLOW = 0,
    GW_BLOCK = 1
} gw_verdict;

/* 解析日志级别：CRI/WRN/INF 分别返回 5/3/1，未知返回 0，NULL 或长度不足返回 -1 */
int gw_parse_severity(const char *line);

/* 三个条件同时命中才拦截，用于 MC/DC 用例设计演示 */
gw_verdict gw_classify(int is_malware, int is_url_blocked, int is_dlp);

/* 分数裁剪到 [0,100]；含一处隐式截断 */
int gw_clamp_score(int score);

/* 位掩码：演示有符号左移溢出 */
unsigned gw_mask_bit(void);

/* 风险计分：仅在 full 模式被调用，用于对比覆盖率缺口 */
int gw_risk_score(const char *line, int *out);

#endif /* GATEWAY_LOG_H */
