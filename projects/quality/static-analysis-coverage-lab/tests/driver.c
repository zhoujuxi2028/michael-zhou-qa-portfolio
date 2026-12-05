#include <stddef.h>
#include <stdio.h>
#include <string.h>

#include "gateway_log.h"

/* 用例编号与 docs/qa/test-cases/README.md 一一对应 */
static int g_failures;

static void expect_int(const char *name, int got, int want)
{
    if (got != want) {
        printf("FAIL %-28s got=%d want=%d\n", name, got, want);
        g_failures++;
        return;
    }
    printf("PASS %-28s %d\n", name, got);
}

int main(int argc, char **argv)
{
    /*
     * full    : 达标用例集（21 条，MC/DC 100%）
     * partial : 故意缺 14 条用例，用于演示覆盖率缺口与未覆盖分支分析
     */
    int partial = (argc > 1 && strcmp(argv[1], "--partial") == 0);

    /* 日志级别解析：长度分支 + 循环首个分隔符 + 四种前缀 */
    /* TC-001 */ expect_int("severity CRI", gw_parse_severity("CRI:malware"), 5);
    /* TC-002 */ expect_int("severity WRN", gw_parse_severity("WRN:url"), 3);
    if (!partial) {
        /* TC-003 */ expect_int("severity INF", gw_parse_severity("INF:info"), 1);
        /* TC-004 */ expect_int("severity unknown", gw_parse_severity("DBG:x"), 0);
        /* TC-005 */ expect_int("severity too short", gw_parse_severity("CR"), -1);
        /* TC-006 */ expect_int("severity loop hit", gw_parse_severity("INF"), 1);
    }

    /* MC/DC：三条条件全真基线，再逐条翻转（四对独立性证据） */
    /* TC-011 */ expect_int("classify TTT", gw_classify(1, 1, 1), GW_BLOCK);
    if (!partial) {
        /* TC-012 */ expect_int("classify FTT", gw_classify(0, 1, 1), GW_ALLOW);
        /* TC-013 */ expect_int("classify TFT", gw_classify(1, 0, 1), GW_ALLOW);
        /* TC-014 */ expect_int("classify TTF", gw_classify(1, 1, 0), GW_ALLOW);
    }

    /* 分数裁剪 */
    /* TC-007 */ expect_int("clamp middle", gw_clamp_score(42), 42);
    /* TC-008 */ expect_int("clamp low", gw_clamp_score(-5), 0);
    /* TC-009 */ expect_int("clamp high", gw_clamp_score(150), 100);
    /* TC-010 */ expect_int("mask bit", (int)gw_mask_bit() < 0 ? 1 : 0, 1);

    /* 风险计分：full 模式才覆盖，用于对比函数覆盖缺口 */
    if (!partial) {
        int score = 0;
        /* TC-015 */ expect_int("risk score", gw_risk_score("WRN:x", &score), 0);
        /* TC-016 */ expect_int("risk score value", score, 60);
        /* TC-017 */ expect_int("risk score null out", gw_risk_score("WRN:x", NULL), -2);
        /* TC-018 */ expect_int("risk score bad line", gw_risk_score("CR", &score), -1);
        /* TC-019 */ expect_int("severity null line", gw_parse_severity(NULL), -1);
        /* TC-020 */ expect_int("risk score unknown prefix", gw_risk_score("DBG:x", &score), 0);
        /* TC-021 */ expect_int("risk score unknown value", score, 0);
    }

    printf("\n%s failures=%d\n", g_failures == 0 ? "RESULT PASS" : "RESULT FAIL", g_failures);
    (void)sizeof(size_t);
    return g_failures == 0 ? 0 : 1;
}
