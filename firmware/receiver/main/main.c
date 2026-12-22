#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "ws_radio.h"
#include "ws_wire.h"
#include "edge.h"
#include "freertos/task.h"
#include "esp_system.h"
#include <inttypes.h>

#ifndef CONFIG_ESP_WIFI_CSI_ENABLED
#error "Enable ESP Wi-Fi CSI in sdkconfig"
#endif

static QueueHandle_t pending;
static uint32_t boot_id;
static QueueHandle_t samples, reports;
typedef struct {
    uint64_t seq, time;
    int8_t qi[8], rssi;
} sample;
typedef struct {
    ws_result result;
    uint32_t faults, latency, overflow, lost;
    bool calibrated;
} report;

// Optional board adapters. Synchronization means durable receipt, never human ACK.
__attribute__((weak)) bool ws_load_profile(ws_profile *p) { return false; }
__attribute__((weak)) void ws_warn(uint32_t boot, const ws_result *e) {}
__attribute__((weak)) bool ws_persist(uint32_t boot, const ws_result *e) { return false; }
__attribute__((weak)) bool ws_forward(uint32_t boot, const ws_result *e) { return false; }
__attribute__((weak)) void ws_reconnect(void) {}
__attribute__((weak)) void ws_watchdog(void) {}

static QueueHandle_t alarms;
static void sync_task(void *arg)
{
    static ws_outbox outbox;
    ws_result item;
    for (;;) {
        if (outbox.count<WS_CAPACITY && xQueueReceive(alarms,&item,pdMS_TO_TICKS(500))) {
            ws_persist(boot_id,&item);
            ws_enqueue(&outbox,item);
        }
        if (outbox.count) {
            ws_result *head=&outbox.items[outbox.start];
            ws_reconnect();
            if (ws_forward(boot_id,head)) ws_ack(&outbox,head->seq);
            else vTaskDelay(pdMS_TO_TICKS(250));
        }
    }
}

static void inference(void *arg)
{
    static ws_edge edge;
    ws_profile p={0};
    bool valid=ws_load_profile(&p) && ws_valid(&p) &&
        p.link==CONFIG_WS_LINK && p.channel==CONFIG_WS_CHANNEL;
    sample in={0};
    uint32_t overflow=0,lost=0;
    for (;;) {
        bool received=xQueueReceive(samples,&in,pdMS_TO_TICKS(1000));
        float row[4];
        report msg={0};
        bool healthy=received && CONFIG_WS_RATE==50 && in.rssi>=-85 &&
            ws_prepare(in.qi,8,NULL,row);
        int64_t start=esp_timer_get_time();
        int state=ws_push(&edge,healthy?row:NULL,in.seq,in.time,valid?&p:NULL,&msg.result);
        ws_watchdog();
        if (state==WS_FILL) continue;
        msg.latency=esp_timer_get_time()-start;
        msg.result.state=state;
        if (state==WS_FAULT) {
            msg.result.seq=in.seq;
            msg.result.time=esp_timer_get_time();
            msg.result.label=7;
        }
        if (state==WS_EVENT) {
            ws_warn(boot_id,&msg.result);
            if (!xQueueSend(alarms,&msg.result,0)) ++overflow;
        }
        msg.faults=edge.faults;
        msg.overflow=overflow;
        msg.lost=lost;
        msg.calibrated=valid;
        if (!xQueueSend(reports,&msg,0)) ++lost;
    }
}

static void capture(void *ctx, wifi_csi_info_t *info)
{
    (void)ctx;
    static uint64_t seq;
    static uint32_t dropped;
    if (!info || memcmp(info->mac, ws_sender, 6) != 0) {
        return;
    }
    uint64_t index = seq++;
    if (!info->buf || info->len != WS_BYTES || info->rx_ctrl.channel != CONFIG_WS_CHANNEL ||
            info->rx_ctrl.sig_mode != 0 || info->rx_ctrl.cwb != 0) {
        ++dropped;
        return;
    }
    ws_frame item = {
        .boot = boot_id, .sequence = index, .time_us = esp_timer_get_time(),
        .link = CONFIG_WS_LINK, .rate = CONFIG_WS_RATE, .channel = CONFIG_WS_CHANNEL,
        .rssi = info->rx_ctrl.rssi, .invalid = info->first_word_invalid, .dropped = dropped
    };
    memcpy(item.data, info->buf, WS_BYTES);
    if (CONFIG_WS_MODE!=1) {
        sample edge={.seq=index,.time=item.time_us,.rssi=item.rssi};
        memcpy(edge.qi,item.data+4,8);
        xQueueSend(samples,&edge,0);
    }
    if (CONFIG_WS_MODE!=2 && xQueueSend(pending, &item, 0) != pdTRUE) {
        ++dropped;
    }
}

void app_main(void)
{
    pending = xQueueCreate(CONFIG_WS_MODE==2?1:32, sizeof(ws_frame));
    ESP_ERROR_CHECK(pending ? ESP_OK : ESP_ERR_NO_MEM);
    ws_radio_start(false);
    boot_id = esp_random();
    if (CONFIG_WS_MODE!=1) {
        samples=xQueueCreate(32,sizeof(sample));
        reports=xQueueCreate(8,sizeof(report));
        alarms=xQueueCreate(8,sizeof(ws_result));
        ESP_ERROR_CHECK(samples && reports && alarms ? ESP_OK : ESP_ERR_NO_MEM);
        ESP_ERROR_CHECK(xTaskCreate(inference,"ws_infer",6144,NULL,5,NULL)==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
        ESP_ERROR_CHECK(xTaskCreate(sync_task,"ws_sync",3072,NULL,3,NULL)==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
    }
    wifi_csi_config_t mode = {.lltf_en = true};
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&mode));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(capture, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));

    ws_frame frame;
    char line[WS_LINE];
    for (;;) {
        if (xQueueReceive(pending, &frame, pdMS_TO_TICKS(20)) == pdTRUE) {
            size_t count = ws_encode(&frame, line);
            if (!count || fwrite(line, 1, count, stdout) != count || fflush(stdout)) {
                ESP_ERROR_CHECK(ESP_FAIL);
            }
        }
        report m;
        if (CONFIG_WS_MODE!=1 && xQueueReceive(reports,&m,0)) {
            printf("WE1,%" PRIu32 ",%d,%d,%" PRIu64 ",%" PRIu64 ",%d,%d,%.5f,%.5f,"
                   "%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%d\n",
                   boot_id,CONFIG_WS_MODE,ws_version(),m.result.seq,m.result.time,
                   m.result.state,m.result.label,m.result.confidence,m.result.fall,
                   m.latency,esp_get_free_heap_size(),m.faults,m.overflow,m.lost,m.calibrated);
            fflush(stdout);
        }
    }
}
