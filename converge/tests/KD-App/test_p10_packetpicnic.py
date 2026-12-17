"""Phase 10 PacketPicnic: chargeback allocation, service availability and the strategic grid."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p10_kd_course import place_all, sim_ok, run

KIND, SLUG = "courses", "packetpicnic-information-systems"


def test_packetpicnic_baseline(page):
    sim_ok(page, KIND, SLUG, "allocate", [
        ("Charge to team A", 33.33, 0.005),
        ("Cents left over", 1, 0.01),
    ])


def test_packetpicnic_2(page):
    sim_ok(page, KIND, SLUG, "allocate", [("Charge to team A", 50, 0.01)], steps=[("Usage of team A", 2)])


def test_packetpicnic_3(page):
    sim_ok(page, KIND, SLUG, "services", [
        ("Both needed (in a chain)", 81, 0.001),
        ("Either one is enough (side by side)", 99, 0.001),
    ])


def test_packetpicnic_4(page):
    place_all(page, KIND, SLUG, "impact", [
        ("A pilot booking app that tests a new service nobody relies on yet", "Turnaround: low dependence, high impact"),
        ("The live booking platform that both runs the business and wins customers", "Strategic: high dependence, high impact"),
        ("A tool that archives old meeting notes", "Support: low dependence, low impact"),
        ("The payroll and ledger system that must run every day", "Factory: high dependence, low impact"),
    ], "Little depends on it today")


if __name__ == "__main__":
    run([
        ("test_packetpicnic_baseline", test_packetpicnic_baseline),
        ("test_packetpicnic_2", test_packetpicnic_2),
        ("test_packetpicnic_3", test_packetpicnic_3),
        ("test_packetpicnic_4", test_packetpicnic_4),
    ])
