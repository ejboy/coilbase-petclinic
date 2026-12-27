package pvrlabs.coilbase.samples.petclinic.owner;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import static java.util.stream.Collectors.groupingBy;
import static java.util.stream.Collectors.mapping;
import static java.util.stream.Collectors.toList;
import pvrlabs.coilbase.Repository;
import pvrlabs.coilbase.RepositoryContext;
import pvrlabs.coilbase.SqlStatement;

public final class VisitRepository extends Repository {
    private static final SqlStatement FOR_PET = SqlStatement.of("SELECT id,visit_date,description FROM visits WHERE pet_id=:pet ORDER BY visit_date,id");
    private static final SqlStatement FOR_OWNER = SqlStatement.of("""
            SELECT v.id, v.visit_date, v.description, v.pet_id
            FROM visits v JOIN pets p ON p.id = v.pet_id
            WHERE p.owner_id = :owner
            ORDER BY v.pet_id, v.visit_date, v.id
            """);
    private static final SqlStatement INSERT = SqlStatement.of("INSERT INTO visits(pet_id,visit_date,description) SELECT id,:date,:description FROM pets WHERE id=:pet AND owner_id=:owner");

    public VisitRepository(RepositoryContext db) { super(db); }

    private record PetVisit(int petId, Visit visit) { }

    private static Visit map(java.sql.ResultSet row) throws java.sql.SQLException {
        return new Visit(row.getInt("id"), row.getObject("visit_date", LocalDate.class), row.getString("description"));
    }

    Map<Integer, List<Visit>> forOwner(int ownerId) {
        return db.query(FOR_OWNER, query -> query.bind("owner", ownerId)
                .map((row, context) -> new PetVisit(row.getInt("pet_id"), map(row)))
                .collect(groupingBy(PetVisit::petId, mapping(PetVisit::visit, toList()))));
    }

    List<Visit> forPet(int petId) {
        return db.query(FOR_PET, query -> query.bind("pet", petId).map((row, context) -> map(row)).list());
    }

    int insert(int ownerId, int petId, LocalDate date, String description) {
        return db.update(INSERT, query -> query.bind("owner", ownerId).bind("pet", petId)
                .bind("date", date).bind("description", description).execute());
    }
}
