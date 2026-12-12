package office;

import com.sun.net.httpserver.*;
import office.wire.*;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.concurrent.Executors;

public final class Server {
    private static void handle(HttpExchange exchange, CaseRoutes routes) throws IOException {
        Reply result;
        try {
            byte[] input = exchange.getRequestBody().readAllBytes();
            Map<String,Object> body = input.length == 0 ? Map.of() :
                    Fields.object(Json.read(new String(input,StandardCharsets.UTF_8)));
            result = routes.dispatch(exchange.getRequestMethod(),exchange.getRequestURI().getPath(),body);
        } catch (Failure e) {
            result = Reply.error(e.status,e.getMessage());
        } catch (IllegalArgumentException e) {
            result = Reply.error(400,"Invalid request");
        } catch (RuntimeException e) {
            e.printStackTrace(System.err);
            result = Reply.error(500,"Workflow service unavailable");
        }
        byte[] output = Json.write(result.body()).getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type","application/json; charset=utf-8");
        exchange.sendResponseHeaders(result.status(),output.length);
        try (var stream = exchange.getResponseBody()) { stream.write(output); }
        finally { exchange.close(); }
    }

    public static void main(String[] args) throws Exception {
        try (var rules = new RuleWorker(); var threads = Executors.newVirtualThreadPerTaskExecutor()) {
            HttpServer app = HttpServer.create(new InetSocketAddress("127.0.0.1",0),64);
            app.setExecutor(threads);
            var routes = new CaseRoutes(rules);
            app.createContext("/", exchange -> handle(exchange,routes));
            app.start();
            System.out.println(Json.write(Map.of("port",app.getAddress().getPort())));
            System.out.flush();
            try { while (System.in.read() != -1) { /* supervisor control channel */ } }
            finally { app.stop(0); }
        }
    }
}
