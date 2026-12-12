import json
import sys
from book import Book
from errors import Rejected

def main():
    book = Book(sys.argv[1])
    try:
        for raw in sys.stdin:
            try:
                result = {"ok": True, **book.dispatch(json.loads(raw))}
            except Rejected as err:
                result = {"ok": False, "code": str(err)}
            print(json.dumps(result, ensure_ascii=False), flush=True)
    finally:
        book.close()

if __name__ == "__main__":
    main()
