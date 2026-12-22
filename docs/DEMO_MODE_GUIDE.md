# Simulation exercises

Sign in as admin and open Demo controls. Choose a room. All scenarios use generated inputs or mock communication state. No physical radios, modems, SMS, email, push or public services.

1. Choose standing, walking, empty_room, sitting, lying_down or water. Inspect the next clip in Live monitoring. Background interference may change the prediction. Water adds a shower overlay.
2. Choose fall. The simulated shower and pulse run through both inference paths. Review emergency evidence. The following clips switch to lying down. Use escalate before ack to force a due timer or wait for its configured interval. Acknowledgement leaves the incident open. Resolve it from Emergency alerts.
3. Choose offline to disable both simulated external routes or cellular to leave only mock LTE available. Trigger another fall and inspect history. Choose restore to reconnect. A queued attempt can be forwarded. Local buzzer acceptance remains simulated.
4. Choose disconnect to toggle the receiver. Choose poor to simulate jitter and weak reception. A degraded clip cannot prove inactivity. Restore the receiver and select a normal scenario. Resolve open fall incidents before calibrate. Calibration uses a separate synthetic vacancy fixture.
5. Add a fictional caregiver with a unique password and restricted rooms. Sign out and verify limited access. No caregiver receives a real message.

Settings, alerts and activity persist. Scenario selections and simulated connectivity reset on process restart. Test outputs do not establish field performance.

## Accelerated review

Choose Standing and compare the selected label with the CNN result. Select Prolonged inactivity to generate a lying-down clip with a simulated 180-second time jump. A healthy simulated link opens one warning on scenario entry. Review and resolve it in Emergency alerts. The demo does not observe three minutes of elapsed inactivity. Toggle receiver to check offline handling and toggle again to recover.

![Scenario controls](demo-controls.png)
