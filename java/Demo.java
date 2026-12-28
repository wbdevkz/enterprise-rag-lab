import java.util.*;
import java.util.function.Function;

public class Demo {
    record Passage(String id, String text) {}
    record Hit(Passage passage, double score) {}
    record Answer(String citation, String quote, String source) {}

    static List<String> tokens(String text) {
        return Arrays.stream(text.toLowerCase(Locale.ROOT).split("[^a-z0-9]+"))
            .filter(t -> t.length() > 2).toList();
    }

    static List<Hit> search(List<Passage> docs, String query) {
        var corpus = docs.stream().map(p -> tokens(p.text())).toList();
        double average = corpus.stream().mapToInt(List::size).average().orElse(0);
        if (average == 0) return List.of();
        var hits = new ArrayList<Hit>();
        var terms = new HashSet<>(tokens(query));
        for (int i = 0; i < docs.size(); i++) {
            var words = corpus.get(i);
            double score = 0;
            int matches = 0;
            for (String term : terms) {
                int tf = Collections.frequency(words, term);
                if (tf == 0) continue;
                matches++;
                long df = corpus.stream().filter(w -> w.contains(term)).count();
                double idf = Math.log1p((docs.size() - df + 0.5) / (df + 0.5));
                score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * words.size() / average));
            }
            if (matches >= 2) hits.add(new Hit(docs.get(i),score));
        }
        hits.sort(Comparator.comparingDouble(Hit::score).reversed().thenComparing(h -> h.passage.id));
        return hits;
    }

    static Answer answer(List<Passage> docs, String question, Function<String,String> infer) {
        var hits = search(docs,question);
        if (hits.isEmpty()) return new Answer("", "", "no evidence");
        var p = hits.get(0).passage;
        String reply = infer.apply("Return only the ID, a pipe and one exact sentence answering "
                + question + " from " + p.id + " | " + p.text);
        String[] parts = reply.split("[|]",2);
        if (parts.length == 2 && parts[0].strip().equals(p.id)
                && Arrays.asList(p.text.split("(?<=\\.) +")).contains(parts[1].strip()))
            return new Answer(p.id,parts[1].strip(),"model-selected quote");
        return new Answer(p.id,p.text,"evidence only");
    }

    public static void main(String[] args) {
        var docs = List.of(
            new Passage("P02","Check the provider settlement status before a payment retry."),
            new Passage("A07","Temporary admin access expires after 30 minutes."),
            new Passage("K11","Duplicate Kafka events with the same event ID and payload are ignored. A conflicting payload is quarantined."));
        String q = "How are duplicate Kafka events handled?";
        assert answer(docs,q,x -> "A07|Invented").source.equals("evidence only");
        assert answer(docs,q,x -> "K11|Invented").source.equals("evidence only");
        assert answer(docs,q,x -> "K11|A conflicting payload is quarantined.").source.startsWith("model");
        assert answer(docs.subList(0,2),q,x -> {throw new AssertionError();}).citation.isEmpty();
        assert search(docs,"admin access").get(0).passage.id.equals("A07");
        assert search(docs,"payment retry").get(0).passage.id.equals("P02");
        for (String query : List.of(q,"temporary admin access","payment retry"))
            System.out.println(answer(docs,query,Model::ask));
    }
}
