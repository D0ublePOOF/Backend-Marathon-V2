import java.net.URLClassLoader;
import java.nio.file.*;
import java.util.*;
import javax.tools.ToolProvider;

class Launch {
    public static void main(String[] args) throws Exception {
        Path classes = Path.of("build", "classes").toAbsolutePath();
        Files.createDirectories(classes);
        List<String> compiler = new ArrayList<>(List.of("-encoding", "UTF-8", "--release", "21", "-d", classes.toString()));
        for (String root : List.of("src", "tests")) {
            try (var paths = Files.walk(Path.of(root))) {
                paths.filter(p -> p.toString().endsWith(".java")).sorted().forEach(p -> compiler.add(p.toString()));
            }
        }
        if (ToolProvider.getSystemJavaCompiler().run(null, null, null, compiler.toArray(String[]::new)) != 0)
            throw new IllegalStateException("Compilation failed");
        try (var loader = new URLClassLoader(new java.net.URL[]{classes.toUri().toURL()})) {
            Class.forName(args[0], true, loader).getMethod("main", String[].class)
                .invoke(null, (Object) Arrays.copyOfRange(args, 1, args.length));
        }
    }
}
