#pragma once
#include <stddef.h>
#include <stdint.h>

#define WS_BYTES 128
#define WS_LINE 400

typedef struct {
    uint32_t boot, dropped;
    uint64_t sequence, time_us;
    uint8_t link, channel, rate, invalid;
    int8_t rssi;
    uint8_t data[WS_BYTES];
} ws_frame;

size_t ws_encode(const ws_frame *frame, char out[WS_LINE]);
