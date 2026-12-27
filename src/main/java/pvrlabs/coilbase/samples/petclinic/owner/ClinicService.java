package pvrlabs.coilbase.samples.petclinic.owner;

import java.sql.SQLException;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import pvrlabs.coilbase.RepositoryContext;

/** Owns the transaction boundaries for writes. */
public final class ClinicService {
    private final RepositoryContext db;
    private final OwnerRepository owners;
    private final PetRepository pets;
    private final VisitRepository visits;

    public ClinicService(RepositoryContext db, OwnerRepository owners, PetRepository pets, VisitRepository visits) {
        this.db = db;
        this.owners = owners;
        this.pets = pets;
        this.visits = visits;
    }
    private static Pet withVisits(Pet pet, List<Visit> history) {
        return new Pet(pet.id(), pet.ownerId(), pet.name(), pet.birthDate(), pet.type(), history);
    }
    private List<Pet> petsWithVisits(int ownerId) {
        var owned = pets.forOwner(ownerId);
        if (owned.isEmpty()) return List.of();
        var histories = visits.forOwner(ownerId);
        return owned.stream().map(pet -> withVisits(pet, histories.getOrDefault(pet.id(), List.of()))).toList();
    }
    Optional<Owner> findOwner(int id) {
        return owners.find(id).map(owner -> new Owner(owner.id(), owner.firstName(), owner.lastName(),
                owner.address(), owner.city(), owner.telephone(), petsWithVisits(id)));
    }
    Optional<Pet> findPet(int ownerId, int petId) {
        return pets.find(ownerId, petId).map(pet -> withVisits(pet, visits.forPet(pet.id())));
    }
    List<Owner> searchOwners(String name, int offset) { return owners.search(name, offset); }
    int countOwners(String name) { return owners.count(name); }
    int createOwner(OwnerForm form) { return db.transactional(() -> owners.insert(form)); }
    List<PetType> petTypes() { return pets.types(); }
    boolean hasPetNamed(int ownerId, String name, int exceptId) { return pets.duplicate(ownerId, name, exceptId); }
    void updateOwner(int id, OwnerForm form) { db.transactional(() -> owners.update(id, form)); }

    void createPet(int ownerId, String name, LocalDate date, int typeId) {
        db.transactional(() -> pets.insert(ownerId, name, date, typeId));
    }
    boolean updatePet(int ownerId, int petId, String name, LocalDate date, int typeId) {
        return db.transactional(() -> pets.update(ownerId, petId, name, date, typeId) == 1);
    }
    boolean bookVisit(int ownerId, int petId, LocalDate date, String description) {
        return db.transactional(() -> visits.insert(ownerId, petId, date, description) == 1);
    }
    static boolean duplicatePetConstraint(Throwable error) {
        for (Throwable cause = error; cause != null; cause = cause.getCause()) {
            if (cause instanceof SQLException sql && "23505".equals(sql.getSQLState())
                    && sql.getMessage() != null && sql.getMessage().toLowerCase(java.util.Locale.ROOT).contains("unique_owner_pet_name")) return true;
        }
        return false;
    }
}
