package pvrlabs.coilbase.samples.petclinic.vet;

import java.util.List;

public record VetPage(List<Vet> content, int totalPages) {
    public VetPage {
        content = List.copyOf(content);
    }
}
