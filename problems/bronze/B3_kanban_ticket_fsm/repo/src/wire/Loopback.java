package wire;

import com.sun.net.httpserver.HttpServer;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

public final class Loopback {
    public static HttpServer start(Endpoint api) throws Exception {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 64);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/", x -> {
            Reply reply;
            try {
                var fields = Form.read(x.getRequestURI().getRawQuery());
                fields.putAll(Form.read(new String(x.getRequestBody().readAllBytes(), StandardCharsets.UTF_8)));
                reply = api.handle(x.getRequestMethod(), x.getRequestURI().getPath(), fields);
            } catch (Business e) {
                reply = Reply.error(e.status, e.getMessage());
            } catch (IllegalArgumentException e) {
                reply = Reply.error(400, "invalid_field");
            } catch (RuntimeException e) {
                e.printStackTrace(System.err);
                reply = Reply.error(500, "unavailable");
            }
            byte[] body = Json.encode(reply.body()).getBytes(StandardCharsets.UTF_8);
            x.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
            x.sendResponseHeaders(reply.status(), body.length);
            try (var stream = x.getResponseBody()) { stream.write(body); } finally { x.close(); }
        });
        server.start();
        return server;
    }
}
