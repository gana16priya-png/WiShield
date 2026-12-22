#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#define WS_WINDOW 64
#define WS_HOP 16
#define WS_BINS 4
#define WS_CLASSES 8
#define WS_CAPACITY 8

typedef struct {
    uint32_t version, link, channel;
    float center[4], noise[4], weight[4];
} ws_profile;

typedef struct {
    float rows[64][4];
    uint64_t seq, time, trigger, until;
    unsigned next, filled, hop, streak, quiet, faults;
} ws_edge;

typedef struct {
    uint64_t time, seq;
    float fall, confidence, mean, variance, rapid;
    int label, state;
} ws_result;

enum { WS_FAULT=-1, WS_FILL, WS_NORMAL, WS_PENDING, WS_EVENT };
typedef struct {
    ws_result items[WS_CAPACITY];
    unsigned start, count, overflow;
} ws_outbox;

int ws_version(void);
bool ws_valid(const ws_profile *p);
bool ws_prepare(const int8_t *qi, size_t bytes, const ws_profile *p, float out[4]);
bool ws_predict(const float *x, size_t n, float scores[8]);
int ws_push(ws_edge *s, const float row[4], uint64_t seq, uint64_t time,
            const ws_profile *profile, ws_result *out);
bool ws_enqueue(ws_outbox *q, ws_result item);
bool ws_ack(ws_outbox *q, uint64_t seq);
