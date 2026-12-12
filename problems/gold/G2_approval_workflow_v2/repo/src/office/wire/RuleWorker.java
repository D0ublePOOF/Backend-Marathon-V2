package office.wire;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.concurrent.TimeUnit;

public final class RuleWorker implements AutoCloseable {
    private final Process child;
    private final BufferedWriter input;
    private final BufferedReader output;

    public RuleWorker() throws IOException {
        String python = System.getenv().getOrDefault("WORKFLOW_PYTHON", "python");
        child = new ProcessBuilder(python, "-B", "-m", "app.main").redirectError(ProcessBuilder.Redirect.INHERIT).start();
        input = child.outputWriter(StandardCharsets.UTF_8);
        output = child.inputReader(StandardCharsets.UTF_8);
    }

    public synchronized Object ask(String kind, Map<String,Object> body) {
        try {
            input.write(Json.write(Map.of("kind", kind, "body",body)));
            input.newLine();
            input.flush();
            String line = output.readLine();
            if (line == null) throw new IOException("Rulebook unavailable");
            var reply = Fields.object(Json.read(line));
            int status = ((Number)reply.get("status")).intValue();
            if (status != 200) throw new Failure(status, String.valueOf(reply.get("value")));
            return reply.get("value");
        } catch (IOException exc) {
            throw new Failure(503, "Rulebook unavailable");
        }
    }

    public void close() throws Exception {
        input.close();
        if (!child.waitFor(2, TimeUnit.SECONDS)) child.destroyForcibly().waitFor();
        output.close();
    }
}
