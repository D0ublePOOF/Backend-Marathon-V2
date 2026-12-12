package board;

final class RoutePolicy {
    static boolean read(String method, String path) {
        return method.equals("GET") && path.equals("/board/card");
    }
    static boolean write(String method) {
        return method.equals("POST");
    }
}

