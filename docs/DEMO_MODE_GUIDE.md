# A 75-second WiShield demo

Before presenting, use [Windows setup](../README.md#start-on-windows), sign in locally and select Living Room with no open incidents. Keep the **DEMO MODE** badge visible. The [short animated preview](wishield-demo.gif) uses real application captures. The times below are a suggested live narration.

| Seconds | Show | Explain |
|---|---|---|
| 0–8 | [Overview](dashboard-desktop.png) | Four simulated rooms report signal quality. No camera or wearable supplies the input. |
| 8–18 | Live monitoring | Trace raw and filtered CSI, point out the latest CNN prediction and show the subcarrier heatmap. |
| 18–28 | [Demo controls](demo-controls.png) → Standing | Compare the selected activity with the predicted class. Discuss any disagreement. |
| 28–38 | Recalibrate → Running water | A generated vacant-room clip sets the baseline. Running water adds simulated interference. |
| 38–52 | LTE fallback → Potential fall → Escalate now | The host evaluates a pulse, then the simulated service attempts delivery while internet access is off. Escalate before acknowledging. |
| 52–64 | Emergency alerts → Delivery & audit history | Show the mock SMS attempt and secondary contact. Acknowledge, then resolve. [Mobile view](dashboard-mobile.png). |
| 64–75 | [AI models](phase9-dashboard.png) | Compare the forest with the CNN on 96 synthetic windows. All four host variants missed a separate short surrogate event. Real-world reliability is unknown. |

Restore internet in Demo controls. All [screenshot and icon notices](../THIRD_PARTY_NOTICES.md#dashboard-artwork-and-screenshots) apply to the preview.

## Additional exercises

1. Use Toggle receiver to toggle the receiver. Choose poor to simulate jitter and weak reception. A degraded clip cannot prove inactivity. Restore the receiver and select a normal scenario. Resolve open fall incidents before calibrate. Calibration uses a separate synthetic vacancy fixture.
2. Add a fictional caregiver with a unique password and restricted rooms. Sign out and verify limited access. No caregiver receives a real message.

Settings, alerts and activity persist. Scenario selections and simulated connectivity reset on process restart. Test outputs do not establish field performance.

## Accelerated review

Choose Standing and compare the selected label with the CNN result. Select Prolonged inactivity to generate a lying-down clip with a simulated 180-second time jump. A healthy simulated link opens one warning on scenario entry. Review and resolve it in Emergency alerts. The demo does not observe three minutes of elapsed inactivity. Toggle receiver to check offline handling and toggle again to recover.

![Scenario controls](demo-controls.png)
