# Dashboard walkthrough

Start with [deployment](DEPLOYMENT_GUIDE.md) and sign in. The persistent demo badge applies to every page. No page indicates physical protection. Use the menu on narrow screens and the theme control under Settings.

- Overview shows simulated rooms, connected device pairs, open incidents and average signal quality. Select a room to inspect its latest trace.
- Live monitoring shows bin magnitudes, spectra, model prediction, confidence, loss and host replay timing. A missing link is a fault. A disconnected browser shows a stale snapshot until reload.
- Rooms and Devices let administrators configure aliases, pair transmitter and receiver, change matching channels and regenerate an empty synthetic calibration. Editing an existing ID updates that record.
- Emergency alerts distinguishes potential falls and monitoring faults. Expand history before acknowledgement. An operator must separately resolve, cancel or mark false alarms. No message is sent externally.
- Activity analytics uses UTC date ranges, clip counts, a recent signal and interference series and CSV export. Inactivity is a proxy based on consecutive sitting or lying predictions with no more than 15 seconds between clips. It cannot establish actual occupancy, health or safety.
- Caregivers creates local accounts with selected rooms, priority and mock notification preference. Editing resets the password. Use fictional aliases only. The first configured contact replaces placeholder destinations. Configure at least one eligible contact per room.
- AI models shows recorded synthetic metrics only. The matrices follow the displayed label order. Phase 5 uses window accuracy and Phase 6 uses event F1.
- Settings controls local theme, thresholds, retention, sharing of transient charts, calibration length and escalation timing. Changes apply to the simulation. The original Phase 4 detector retains its own safety path.

[Desktop screenshot](dashboard-desktop.png) · [Mobile screenshot](dashboard-mobile.png)
