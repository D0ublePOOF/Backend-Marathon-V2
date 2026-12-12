import json
import sys
from spool import Spool
from errors import Disposition

def main():
    spool = Spool(sys.argv[1])
    try:
        for line in sys.stdin:
            try:
                result = {"ok": True, **spool.dispatch(json.loads(line))}
            except Disposition as err:
                result = {"ok": False, "code": str(err)}
            print(json.dumps(result, ensure_ascii=False), flush=True)
    finally:
        spool.close()

if __name__ == "__main__":
    main()
