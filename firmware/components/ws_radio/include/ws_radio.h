#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "sdkconfig.h"

extern const uint8_t ws_sender[6];
void ws_radio_start(bool transmit);
