package wire;

import java.util.Map;

@FunctionalInterface
public interface Endpoint {
    Reply handle(String method, String path, Map<String,String> fields);
}
