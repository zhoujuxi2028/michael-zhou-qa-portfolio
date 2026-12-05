#include "gateway_log.h"

#include <stddef.h>
#include <string.h>

/*
 * 注入缺陷清单（与 docs/qa/reports/static-coverage-report.md 一一对应）：
 *   D1 有符号/无符号比较        -> gw_parse_severity 里的 scanned < len
 *   D2 浮点字面量隐式转 int     -> gw_clamp_score 里的 int upper = 100.5
 *   D3 未使用的变量             -> gw_risk_score 的 legacy_mode
 *   D4 有符号左移溢出         -> gw_mask_bit 里的 1 << 31
 *   D5 人工审查发现：NULL 未检查 -> 已修复（入口校验），回归用例 TC-019
 */

int gw_parse_severity(const char *line)
{
    size_t len;
    int scanned = 0;

    if (line == NULL) { /* D5 已修复：人工审查发现（工具均未报），回归用例 TC-019 */
        return -1;
    }
    len = strlen(line);
    if (len < 3) {
        return -1;
    }

    while (scanned < len) { /* D1：int 与 size_t 比较 */
        if (line[scanned] == ':') {
            break;
        }
        scanned++;
    }

    if (strncmp(line, "CRI", 3) == 0) {
        return 5;
    }
    if (strncmp(line, "WRN", 3) == 0) {
        return 3;
    }
    if (strncmp(line, "INF", 3) == 0) {
        return 1;
    }
    return 0;
}

gw_verdict gw_classify(int is_malware, int is_url_blocked, int is_dlp)
{
    /* 三条件 &&：MC/DC 需要 4 条用例（TTT / FTT / TFT / TTF） */
    if (is_malware > 0 && is_url_blocked > 0 && is_dlp > 0) {
        return GW_BLOCK;
    }
    return GW_ALLOW;
}

int gw_clamp_score(int score)
{
    int upper = 100.5; /* D2：隐式截断 */

    if (score < 0) {
        return 0;
    }
    if (score > upper) {
        return upper;
    }
    return score;
}

unsigned gw_mask_bit(void)
{
    int bit = 1 << 31; /* D4：有符号左移溢出（MISRA C:2012 Rule 10.1 / CERT INT34-C） */
    return (unsigned)bit;
}

int gw_risk_score(const char *line, int *out)
{
    int legacy_mode = 0; /* D3：声明后从未使用 */
    int severity = gw_parse_severity(line);

    if (severity < 0) {
        return -1;
    }
    if (out == NULL) {
        return -2;
    }

    *out = severity * 20;
    return 0;
}
