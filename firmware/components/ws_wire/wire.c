#include "ws_wire.h"
#include <stdio.h>
#include <inttypes.h>

static uint32_t checksum(const char *text, size_t n)
{
    uint32_t value = UINT32_MAX;
    for (size_t i = 0; i < n; ++i) {
        value ^= (uint8_t)text[i];
        for (int bit = 0; bit < 8; ++bit) {
            value = (value >> 1) ^ ((value & 1) ? UINT32_C(0xedb88320) : 0);
        }
    }
    return ~value;
}

size_t ws_encode(const ws_frame *f, char out[WS_LINE])
{
    int prefix = snprintf(out, WS_LINE,
        "WS1,%" PRIu32 ",%d,%" PRIu64 ",%" PRIu64 ",%d,%d,%d,%d,%" PRIu32 ",",
        f->boot, f->link, f->sequence, f->time_us, f->rate, f->channel,
        f->rssi, f->invalid, f->dropped);
    if (prefix < 0 || (size_t)prefix + 2 * WS_BYTES + 11 > WS_LINE) {
        return 0;
    }
    static const char hex[] = "0123456789abcdef";
    size_t n = (size_t)prefix;
    for (size_t i = 0; i < WS_BYTES; ++i) {
        out[n++] = hex[f->data[i] >> 4];
        out[n++] = hex[f->data[i] & 15];
    }
    int tail = snprintf(out + n, WS_LINE - n, ",%08" PRIx32 "\n", checksum(out, n));
    return tail == 10 ? n + 10 : 0;
}
