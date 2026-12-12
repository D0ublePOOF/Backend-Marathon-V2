import json
import sys
from capabilities import effective
from directory_issue import read_issue
from worker_output import send_actions
from shift_compare import compare


def main():
    packet = json.load(sys.stdin)
    member, catalog = read_issue(packet)
    if "shift" in packet:
        print(json.dumps(compare(member, catalog, packet["shift"])))
    else:
        send_actions(sys.stdout, effective(member, catalog))


if __name__ == "__main__":
    main()
