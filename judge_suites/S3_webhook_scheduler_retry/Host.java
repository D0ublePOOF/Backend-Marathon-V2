package dispatch;

import com.sun.net.httpserver.HttpServer;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public final class Host {
    public static void main(String[] args) throws Exception {
        HttpServer server = null;
        try (var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
            for (String line; (line = input.readLine()) != null;) {
                if (server != null) server.stop(0);
                server = wire.Loopback.start(new DispatchRoutes(new HttpCallback(Integer.parseInt(line))));
                System.out.println("PORT " + server.getAddress().getPort());
            }
        } finally {
            if (server != null) server.stop(0);
        }
    }
}
