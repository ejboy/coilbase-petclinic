package pvrlabs.coilbase.samples.petclinic.owner;

import static org.junit.jupiter.api.Assertions.*;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import org.h2.jdbcx.JdbcDataSource;
import org.jdbi.v3.core.Jdbi;
import org.jdbi.v3.core.statement.SqlLogger;
import org.jdbi.v3.core.statement.StatementContext;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import pvrlabs.coilbase.Dialects;
import pvrlabs.coilbase.RepositoryContext;
import pvrlabs.coilbase.samples.petclinic.vet.Specialty;
import pvrlabs.coilbase.samples.petclinic.vet.Vet;
import pvrlabs.coilbase.samples.petclinic.vet.VetRepository;

class ClinicServiceTest {
    protected Jdbi jdbi;
    protected RepositoryContext db;
    protected ClinicService clinic;

    @BeforeEach void prepare() {
        var source = new JdbcDataSource();
        source.setURL("jdbc:h2:mem:" + UUID.randomUUID() + ";DB_CLOSE_DELAY=-1;LOCK_TIMEOUT=10000");
        jdbi = Jdbi.create(source);
        db = RepositoryContext.create(jdbi, Dialects.H2);
        db.executeScriptResource("/schema.sql");
        db.executeScriptResource("/data.sql");
        clinic = new ClinicService(db, new OwnerRepository(db), new PetRepository(db), new VisitRepository(db));
    }

    private static class QueryCounter implements SqlLogger {
        int statements;
        @Override public void logBeforeExecution(StatementContext context) { statements++; }
    }

    @Test void ownerReadsBatchVisitsAndPreservePetAndVisitOrder() {
        var date = LocalDate.of(2025, 1, 1);
        for (int i = 12; i > 0; i--) clinic.createPet(1, "Pet%02d".formatted(i), date, 1);
        var other = new PetRepository(db).forOwner(1).getLast();
        assertTrue(clinic.bookVisit(1, 1, date.plusDays(1), "later"));
        assertTrue(clinic.bookVisit(1, 1, date, "first"));
        assertTrue(clinic.bookVisit(1, other.id(), date, "other pet"));
        assertTrue(clinic.bookVisit(1, 1, date, "second"));

        var logger = new QueryCounter();
        jdbi.setSqlLogger(logger);
        var pets = clinic.findOwner(1).orElseThrow().pets();
        assertEquals(3, logger.statements);
        assertEquals(13, pets.size());
        assertEquals("Leo", pets.getFirst().name());
        assertEquals(List.of("first", "second", "later"),
                pets.getFirst().visits().stream().map(Visit::description).toList());
        for (int i = 1; i <= 12; i++) {
            assertEquals("Pet%02d".formatted(i), pets.get(i).name());
            if (i < 12) assertTrue(pets.get(i).visits().isEmpty());
        }
        assertEquals(clinic.findPet(1, other.id()).orElseThrow(), pets.getLast());
    }

    @Test void ownerWithoutPetsSkipsVisitQuery() {
        int id = clinic.createOwner(new OwnerForm("New", "Owner", "Street", "City", "1234567890"));
        var logger = new QueryCounter();
        jdbi.setSqlLogger(logger);
        assertTrue(clinic.findOwner(id).orElseThrow().pets().isEmpty());
        assertEquals(2, logger.statements);
    }

    @Test void vetReadsCacheFullListAndPagesSeparately() {
        var vets = new VetRepository(db);
        var logger = new QueryCounter();
        jdbi.setSqlLogger(logger);
        var all = vets.findAll();
        assertEquals(2, logger.statements);
        assertEquals(List.of(1, 2, 3, 4, 5, 6), all.stream().map(Vet::id).toList());
        assertTrue(all.getFirst().specialties().isEmpty());
        assertEquals(List.of(new Specialty(3, "dentistry"), new Specialty(2, "surgery")),
                all.get(2).specialties());
        var first = vets.findAll(1).orElseThrow();
        assertEquals(2, first.totalPages());
        assertEquals(all.subList(0, 5), first.content());
        assertEquals(5, logger.statements);
        var second = vets.findAll(2).orElseThrow();
        assertEquals(all.subList(5, 6), second.content());
        assertEquals(8, logger.statements);

        assertThrows(UnsupportedOperationException.class, all::clear);
        assertThrows(UnsupportedOperationException.class, first.content()::clear);
        assertThrows(UnsupportedOperationException.class, all.get(2).specialties()::clear);
        assertEquals(all, vets.findAll());
        assertEquals(first, vets.findAll(1).orElseThrow());
        assertEquals(second, vets.findAll(2).orElseThrow());
        assertEquals(8, logger.statements);
    }

    @Test void invalidVetPagesAreNeverCached() {
        var vets = new VetRepository(db);
        var logger = new QueryCounter();
        jdbi.setSqlLogger(logger);
        assertTrue(vets.findAll(0).isEmpty());
        assertTrue(vets.findAll(-1).isEmpty());
        assertEquals(0, logger.statements);

        assertTrue(vets.findAll(Integer.MAX_VALUE).isEmpty());
        assertTrue(vets.findAll(Integer.MAX_VALUE).isEmpty());
        assertEquals(2, logger.statements);
    }

    @Test void emptyVetDirectoryStillHasAValidFirstPage() {
        jdbi.useHandle(handle -> {
            handle.execute("DELETE FROM vet_specialties");
            handle.execute("DELETE FROM vets");
        });
        var vets = new VetRepository(db);
        var first = vets.findAll(1).orElseThrow();
        assertTrue(first.content().isEmpty());
        assertEquals(0, first.totalPages());
        assertTrue(vets.findAll(2).isEmpty());
    }

    @Test void failedTransactionRollsBackVisitAndConnectionRecovers() {
        var date = LocalDate.now().plusDays(1);
        assertThrows(IllegalStateException.class, () -> db.transactional(() -> {
            assertTrue(clinic.bookVisit(1, 1, date, "rollback marker"));
            throw new IllegalStateException("after insert");
        }));
        assertTrue(clinic.findPet(1, 1).orElseThrow().visits().stream().noneMatch(v -> v.description().equals("rollback marker")));
        assertFalse(clinic.bookVisit(2, 1, date, "wrong owner"));
        assertTrue(clinic.bookVisit(1, 1, date, "recovered"));
        assertTrue(clinic.findPet(1, 1).orElseThrow().visits().stream().anyMatch(v -> v.description().equals("recovered")));
    }

    @Test void datesPaginationAndForeignKeys() {
        assertThrows(RuntimeException.class, () -> clinic.createPet(99999, "NoOwner", LocalDate.of(2020, 1, 1), 1));
        assertThrows(RuntimeException.class, () -> clinic.createPet(1, "NoType", LocalDate.of(2020, 1, 1), 99999));
        assertEquals(10, clinic.countOwners(""));
        assertEquals(5, clinic.searchOwners("", 0).size());
        assertEquals(5, clinic.searchOwners("", 5).size());
        assertTrue(clinic.searchOwners("", 10).isEmpty());
        assertNotNull(clinic.findPet(1, 1).orElseThrow().birthDate());
        var dates = clinic.findPet(6, 8).orElseThrow().visits().stream().map(Visit::date).toList();
        assertEquals(2, dates.size());
        assertTrue(dates.get(0).isBefore(dates.get(1)));
    }

    @Test void competingDuplicateInsertsAndUpdatesAreRejectedByConstraint() throws Exception {
        var start = new CountDownLatch(1);
        try (var executor = Executors.newFixedThreadPool(2)) {
            var a = executor.submit(() -> insertAfter(start, "RacePet"));
            var b = executor.submit(() -> insertAfter(start, "RacePet"));
            start.countDown();
            assertNotEquals(a.get(), b.get());
        }
        assertEquals(1, clinic.findOwner(1).orElseThrow().pets().stream().filter(p -> p.name().equals("RacePet")).count());
        clinic.createPet(1, "OtherRacePet", LocalDate.of(2020, 1, 1), 1);
        var other = clinic.findOwner(1).orElseThrow().pets().stream().filter(p -> p.name().equals("OtherRacePet")).findFirst().orElseThrow();
        var error = assertThrows(RuntimeException.class, () -> clinic.updatePet(1, other.id(), "RacePet", LocalDate.of(2020, 1, 1), 1));
        assertTrue(ClinicService.duplicatePetConstraint(error));
        assertEquals("OtherRacePet", clinic.findPet(1, other.id()).orElseThrow().name());
        assertFalse(clinic.updatePet(2, other.id(), "WrongOwner", LocalDate.of(2020, 1, 1), 1));
    }

    private boolean insertAfter(CountDownLatch start, String name) throws InterruptedException {
        start.await();
        try {
            clinic.createPet(1, name, LocalDate.of(2020, 1, 1), 1);
            return true;
        } catch (RuntimeException error) {
            if (!ClinicService.duplicatePetConstraint(error)) throw error;
            return false;
        }
    }
}
