# Bathroom mode / offline setup only

Use the [simulation command](ROBUSTNESS_EVALUATION.md) or run this Python example from WiShield.

    from pathlib import Path
    from wishield.bathroom.monitor import Mode, replay
    from wishield.bathroom.simulation import scenario
    from wishield.calibration.engine import Engine
    from wishield.calibration.evaluate import fixture
    from wishield.calibration.profile import Link
    from wishield.ml.run import restore

    link = Link("sim-bath", "washroom", "stim", "fixture", "synthetic-01")
    engine = Engine(link)
    engine.calibrate(fixture(link, 620000), vacant=True)
    predict = restore(Path("runs/phase4/cnn.json"))
    row = scenario(link, "fall_like", "shower", 630024)
    result = replay(row, predict, engine, mode=Mode(method="adaptive"))
    print(result["events"], result["review"])

For future authorized work keep radios, computers, USB leads and power supplies in a dry location outside the bathroom, away from splash, condensation and plumbing. Do not route mains extension leads into a bathroom. Keep walkways clear. An exposed board has no demonstrated wet-area protection. Do not handle powered equipment with wet hands. Have a qualified local electrician assess any proposed installation, applicable wet-area rules and residual-current protection. See [Electrical Safety First bathroom guidance](https://www.electricalsafetyfirst.org.uk/safety-advice/home-and-people/bathroom/) for UK safety context. Local requirements apply.

Before recording establish consent, safe protocols, retention and independent oversight. Avoid intentional falls on wet surfaces. Verify dry placement, timing, gain and link quality. Use the [Phase 5 setup guide](ROOM_SETUP_GUIDE.md) per link. Check door positions and relocation independently. Never infer vacancy from stillness.

Pass now_us in the same monotonic clock domain as the last sample or call disconnected(last_us, now_us) from a separate watchdog. A gap of two seconds by default or reversed time indicates a stale link. Replay cannot detect silence without an external clock. Keep faults visible and arrange independent monitoring. This experimental prototype cannot provide emergency protection.
