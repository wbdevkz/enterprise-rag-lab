import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;

final class Model {
    static String ask(String prompt) {
        String bin = System.getenv("LOCAL_MODEL_BIN");
        if (bin == null || !Path.of(bin).isAbsolute()) return "";
        Process child = null;
        try {
            child = new ProcessBuilder(bin).redirectError(ProcessBuilder.Redirect.DISCARD).start();
            try (var input = child.getOutputStream()) {
                input.write(prompt.getBytes(StandardCharsets.UTF_8));
            }
            if (!child.waitFor(30, TimeUnit.SECONDS) || child.exitValue() != 0) return "";
            try (var out = child.getInputStream()) {
                byte[] bytes = out.readNBytes(2049);
                return bytes.length > 2048 ? "" : new String(bytes, StandardCharsets.UTF_8).strip();
            }
        } catch (InterruptedException interrupted) {
            Thread.currentThread().interrupt();
            return "";
        } catch (java.io.IOException unavailable) {
            return "";
        } finally {
            if (child != null && child.isAlive()) child.destroyForcibly();
        }
    }
}
