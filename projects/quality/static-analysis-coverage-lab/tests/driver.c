#include <stddef.h>
#include <stdio.h>
#include <string.h>

#include "gateway_log.h"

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
     * full    : 达标用例集（MC/DC 100%）
     * partial : 故意缺 4 条用例，用于演示覆盖率缺口与未覆盖分支分析
     */
    int partial = (argc > 1 && strcmp(argv[1], "--partial") == 0);

    /* 日志级别解析：长度分支 + 循环首个分隔符 + 四种前缀 */
    expect_int("severity CRI", gw_parse_severity("CRI:malware"), 5);
    expect_int("severity WRN", gw_parse_severity("WRN:url"), 3);
    if (!partial) {
        expect_int("severity INF", gw_parse_severity("INF:info"), 1);
        expect_int("severity unknown", gw_parse_severity("DBG:x"), 0);
        expect_int("severity too short", gw_parse_severity("CR"), -1);
        expect_int("severity loop hit", gw_parse_severity("INF"), 1);
    }

    /* MC/DC：三条条件全真基线，再逐条翻转 */
    expect_int("classify TTT", gw_classify(1, 1, 1), GW_BLOCK);
    if (!partial) {
        expect_int("classify FTT", gw_classify(0, 1, 1), GW_ALLOW);
        expect_int("classify TFT", gw_classify(1, 0, 1), GW_ALLOW);
        expect_int("classify TTF", gw_classify(1, 1, 0), GW_ALLOW);
    }

    /* 分数裁剪 */
    expect_int("clamp middle", gw_clamp_score(42), 42);
    expect_int("clamp low", gw_clamp_score(-5), 0);
    expect_int("clamp high", gw_clamp_score(150), 100);
    expect_int("mask bit", (int)gw_mask_bit() < 0 ? 1 : 0, 1);

    /* 风险计分：full 模式才覆盖，用于对比函数覆盖缺口 */
    if (!partial) {
        int score = 0;
        expect_int("risk score", gw_risk_score("WRN:x", &score), 0);
        expect_int("risk score value", score, 60);
        expect_int("risk score null out", gw_risk_score("WRN:x", NULL), -2);
        expect_int("risk score bad line", gw_risk_score("CR", &score), -1);
    }

    printf("\n%s failures=%d\n", g_failures == 0 ? "RESULT PASS" : "RESULT FAIL", g_failures);
    (void)sizeof(size_t);
    return g_failures == 0 ? 0 : 1;
}
