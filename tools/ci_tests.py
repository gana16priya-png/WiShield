"""Run the complete Windows discovery suite. Unknown skips fail CI."""
import sys
import unittest

OPTIONAL = {
    "tests.test_live.WireTests.test_host_c_encoder",
    "tests.test_edge.Portable.test_lite",
    "tests.test_edge.Portable.test_stream_and_outbox",
    "tests.test_edge.Portable.test_shared_vectors",
}

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    unexpected = []
    for test, reason in result.skipped:
        print(f"SKIPPED {test.id()} ({reason})")
        if test.id() not in OPTIONAL:
            unexpected.append(test.id())
    if unexpected:
        print("Unexpected skips", unexpected)
    sys.exit(int(not result.wasSuccessful() or bool(unexpected)
                 or result.testsRun <= len(result.skipped)))
