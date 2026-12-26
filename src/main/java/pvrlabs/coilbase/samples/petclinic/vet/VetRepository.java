package pvrlabs.coilbase.samples.petclinic.vet;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import static java.util.stream.Collectors.groupingBy;
import static java.util.stream.Collectors.mapping;
import static java.util.stream.Collectors.toList;
import pvrlabs.coilbase.Repository;
import pvrlabs.coilbase.RepositoryContext;
import pvrlabs.coilbase.SqlStatement;

public final class VetRepository extends Repository {
    private static final SqlStatement COUNT = SqlStatement.of("SELECT COUNT(*) FROM vets");
    private static final SqlStatement PAGE = SqlStatement.of("SELECT id,first_name,last_name FROM vets ORDER BY id LIMIT :limit OFFSET :offset");
    private static final SqlStatement ALL = SqlStatement.of("SELECT id,first_name,last_name FROM vets ORDER BY id");
    private static final SqlStatement SPECIALTIES = SqlStatement.of("""
            SELECT vs.vet_id, s.id, s.name
            FROM vet_specialties vs
            JOIN specialties s ON s.id = vs.specialty_id
            WHERE vs.vet_id IN (<vetIds>)
            ORDER BY vs.vet_id, s.name, s.id
            """);

    private static final int PAGE_SIZE = 5;
    private static final Duration CACHE_TTL = Duration.ofMinutes(10);
    private final Cache<String, List<Vet>> allVets = Caffeine.newBuilder()
            .maximumSize(1).expireAfterWrite(CACHE_TTL).build();
    private final Cache<Integer, VetPage> pages = Caffeine.newBuilder()
            .maximumSize(32).expireAfterWrite(CACHE_TTL).build();

    public VetRepository(RepositoryContext db) { super(db); }

    private record VetRow(int id, String firstName, String lastName) { }
    private record VetSpecialty(int vetId, Specialty specialty) { }

    private List<Vet> withSpecialties(List<VetRow> vets) {
        if (vets.isEmpty()) return List.of();

        var specialties = findSpecialtiesByVetIds(vets.stream().map(VetRow::id).toList());
        return vets.stream().map(vet -> new Vet(vet.id(), vet.firstName(), vet.lastName(),
                specialties.getOrDefault(vet.id(), List.of()))).toList();
    }

    private Map<Integer, List<Specialty>> findSpecialtiesByVetIds(List<Integer> vetIds) {
        return db.query(SPECIALTIES, query -> query.bindList("vetIds", vetIds)
                .map((row, context) -> new VetSpecialty(row.getInt("vet_id"),
                        new Specialty(row.getInt("id"), row.getString("name"))))
                .collect(groupingBy(VetSpecialty::vetId, mapping(VetSpecialty::specialty, toList()))));
    }

    private static VetRow map(java.sql.ResultSet row, org.jdbi.v3.core.statement.StatementContext context) throws java.sql.SQLException {
        return new VetRow(row.getInt(1), row.getString(2), row.getString(3));
    }

    public List<Vet> findAll() {
        return allVets.get("vets", key -> loadAll());
    }

    public Optional<VetPage> findAll(int page) {
        return Optional.ofNullable(pages.get(page, this::loadPage));
    }

    private List<Vet> loadAll() {
        return withSpecialties(db.query(ALL, query -> query.map(VetRepository::map).list()));
    }

    private VetPage loadPage(int page) {
        // Caffeine leaves a key absent when its loader returns null.
        if (page < 1) return null;
        int count = db.query(COUNT, query -> query.mapTo(Integer.class).one());
        int totalPages = Math.ceilDiv(count, PAGE_SIZE);
        if (page > Math.max(1, totalPages)) return null;
        if (count == 0) return new VetPage(List.of(), 0);

        var rows = db.query(PAGE, query -> query.bind("limit", PAGE_SIZE)
                .bind("offset", (page - 1) * PAGE_SIZE).map(VetRepository::map).list());
        return new VetPage(withSpecialties(rows), totalPages);
    }
}
