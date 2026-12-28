"""Generate synthetic IT tickets. All names, emails and numbers are fabricated."""
import csv
import random
from pathlib import Path

ISSUES = {
    "Network": ["VPN keeps disconnecting", "WiFi is very slow on floor 3", "cannot reach the file server",
                "internet drops during calls", "DNS lookup fails for the intranet", "no network in the meeting room"],
    "Access": ["password expired and I am locked out", "need access to the finance shared folder",
               "MFA code is not arriving", "account disabled after leave", "permission denied on the HR portal",
               "cannot sign in to email"],
    "Hardware": ["laptop screen is flickering", "keyboard keys are stuck", "printer is jamming",
                 "battery drains in an hour", "docking station does not detect the monitor", "mouse stopped working"],
    "Application": ["Excel crashes when opening large files", "payroll app shows error 500",
                    "Teams will not start after update", "CRM freezes while saving a record",
                    "report export button does nothing", "software installation fails"],
}
OPENERS = ["Hi team,", "Hello,", "Urgent:", "Since this morning", "After yesterday's update", ""]
CLOSERS = ["please help.", "it is blocking my work.", "can someone check?", "thanks.", ""]
VAGUE = ["something is not working on my computer", "system is slow and I cannot work", "getting an error again"]
NAMES = ["Kamal Perera", "Nimali Silva", "Ashan Fernando", "Dilini Jayasuriya"]


def make_ticket(rng, team):
    issue = rng.choice(VAGUE) if rng.random() < 0.04 else rng.choice(ISSUES[team])
    text = f"{rng.choice(OPENERS)} {issue}, {rng.choice(CLOSERS)}"
    if rng.random() < 0.5:
        name = rng.choice(NAMES)
        email = name.lower().replace(" ", ".") + "@example.com"
        text += f" Regards, {name} ({email}, 07{rng.randint(0, 9)} {rng.randint(1000000, 9999999)}, EMP-{rng.randint(1000, 9999)})"
    return " ".join(text.split())


def main(n_per_team=300, seed=42):
    rng = random.Random(seed)
    rows = [(make_ticket(rng, team), team.lower()) for team in ISSUES for _ in range(n_per_team)]
    rows = list(dict(rows).items())  # drop duplicate texts
    rng.shuffle(rows)
    out = Path(__file__).with_name("complaints.csv")
    with out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
