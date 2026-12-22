#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_now.h"
#include "esp_timer.h"
#include "ws_radio.h"

static TaskHandle_t sender;

static void sent(const esp_now_send_info_t *info, esp_now_send_status_t status)
{
    (void)info;
    xTaskNotify(sender, status == ESP_NOW_SEND_SUCCESS ? 1 : 2, eSetValueWithOverwrite);
}

void app_main(void)
{
    ws_radio_start(true);
    sender = xTaskGetCurrentTaskHandle();
    esp_now_peer_info_t peer = {.channel = CONFIG_WS_CHANNEL, .ifidx = WIFI_IF_STA};
    memset(peer.peer_addr, 0xff, sizeof(peer.peer_addr));
    ESP_ERROR_CHECK(esp_now_add_peer(&peer));
    esp_now_rate_config_t phy = {.phymode = WIFI_PHY_MODE_11G, .rate = WIFI_PHY_RATE_6M};
    ESP_ERROR_CHECK(esp_now_set_peer_rate_config(peer.peer_addr, &phy));
    ESP_ERROR_CHECK(esp_now_register_send_cb(sent));

    uint32_t counter = 0;
    int64_t next = esp_timer_get_time();
    for (;;) {
        int64_t now = esp_timer_get_time();
        if (now < next) {
            vTaskDelay(1);
            continue;
        }
        const int64_t interval = 1000000 / CONFIG_WS_RATE;
        next = (now - next >= interval ? now : next) + interval;
        uint32_t payload[] = {0x57533031, counter++};
        esp_err_t rc = esp_now_send(peer.peer_addr, (const uint8_t *)payload, sizeof(payload));
        if (rc != ESP_OK) {
            ESP_LOGW("tx", "submission failed: %s", esp_err_to_name(rc));
            continue;
        }
        uint32_t result = 0;
        if (xTaskNotifyWait(0, UINT32_MAX, &result, pdMS_TO_TICKS(1000)) != pdTRUE) {
            ESP_LOGE("tx", "completion timeout, reset transmitter");
            vTaskSuspend(NULL);
        }
        if (result != 1) {
            ESP_LOGW("tx", "radio send failure");
        }
    }
}
