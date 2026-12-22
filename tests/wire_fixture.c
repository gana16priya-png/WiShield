#include "ws_wire.h"
#include <stdio.h>

int main(void)
{
    ws_frame frame = {.boot = 123, .link = 1, .channel = 6, .rate = 50, .rssi = -52};
    char buffer[WS_LINE];
    for (unsigned i = 0; i < WS_BYTES; ++i) {
        frame.data[i] = (uint8_t)i;
    }
    frame.data[4] = 253;
    for (unsigned n = 0; n < 80; ++n) {
        frame.sequence = n;
        frame.time_us = 20000 * n;
        frame.invalid = n % 2;
        size_t length = ws_encode(&frame, buffer);
        if (!length || fwrite(buffer, 1, length, stdout) != length) {
            return 1;
        }
    }
    return 0;
}
