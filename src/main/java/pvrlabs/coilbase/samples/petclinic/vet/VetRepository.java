package pvrlabs.coilbase.samples.petclinic.vet;

import java.util.List;
import java.util.Map;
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
    public int count() { return db.query(COUNT, query -> query.mapTo(Integer.class).one()); }
    public List<Vet> page(int offset) {
        return withSpecialties(db.query(PAGE, query -> query.bind("limit", 5).bind("offset", offset).map(VetRepository::map).list()));
    }
    public List<Vet> all() { return withSpecialties(db.query(ALL, query -> query.map(VetRepository::map).list())); }
}
