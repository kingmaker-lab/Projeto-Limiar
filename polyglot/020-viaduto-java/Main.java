import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public class Main {
    private static final String USAGE = "Uso: Main [--json] ORIGEM DESTINO < grafo.txt";

    public static void main(String[] args) {
        if (Arrays.equals(args, new String[]{"--help"})) {
            System.out.println(USAGE);
            return;
        }
        if (Arrays.equals(args, new String[]{"--version"})) {
            System.out.println("viaduto 1.1.0");
            return;
        }
        boolean json = args.length > 0 && args[0].equals("--json");
        int first = json ? 1 : 0;
        try {
            if (args.length != first + 2) throw new IllegalArgumentException(USAGE);
            Network graph = new Network();
            var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
            String line;
            int edges = 0;
            while ((line = input.readLine()) != null) {
                if (line.isBlank()) continue;
                var fields = line.strip().split("\\s+");
                if (fields.length != 3 || ++edges > 200000)
                    throw new IllegalArgumentException("expected FROM TO COST, up to 200000 edges");
                graph.add(fields[0], fields[1], Long.parseLong(fields[2]));
            }
            var route = graph.shortest(args[first], args[first + 1]);
            if (route.isEmpty()) {
                System.out.println(json ? "{\"error\":\"unreachable\"}" : "unreachable");
                System.exit(System.out.checkError() ? 3 : 2);
            }
            var value = route.orElseThrow();
            // Node identifiers are restricted to ASCII letters, digits, hyphen and underscore.
            if (json) {
                System.out.printf("{\"cost\":%d,\"path\":[\"%s\"]}%n", value.cost(),
                    String.join("\",\"", value.path()));
            } else {
                System.out.println("cost=" + value.cost());
                System.out.println(String.join(" -> ", value.path()));
            }
            if (System.out.checkError()) System.exit(3);
        } catch (IllegalArgumentException error) {
            System.err.println(error.getMessage());
            System.exit(1);
        } catch (IOException error) {
            System.err.println(error.getMessage());
            System.exit(3);
        }
    }
}
